"""Make a tier list image for every player in players.csv.

    python src/main.py                    # draw images from players.csv
    python src/main.py --form form.csv    # rebuild players.csv from a form export first

Images go to output/, along with output/tiermaker.zip for uploading.
"""
import argparse
import csv
import re
import shutil
import sys
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SRC = Path(__file__).resolve().parent
ASSETS = SRC / 'assets'
PLAYERS = SRC / 'players.csv'
OVERRIDES = SRC / 'overrides.csv'
OUTPUT = SRC.parent / 'output'
FONT_PATH = ASSETS / 'warownia-black-narrow.ttf'

SIZE = 400          # images are SIZE x SIZE
BAND_TOP = 300      # the dark strip behind the name starts here
FONT_SIZE = 80      # largest size a name is drawn at
WORD_GAP = 0.25     # gap between words, as a fraction of the font size

warnings = []


def warn(message):
  warnings.append(message)
  print(f'WARNING: {message}')


# ---------------------------------------------------------------- form export

def parse_answer(answer):
  """'Doombox - 3 Sweet Tooth' -> ('doombox', '3'); 'Random' -> ('random', '0')."""
  answer = answer.strip()
  if answer.lower() == 'random':
    return 'random', '0'
  match = re.match(r'^([A-Za-z]+)\s*-\s*(\d+)', answer)
  if not match:
    return None
  return match.group(1).lower(), match.group(2)


def read_overrides():
  """overrides.csv: form tag -> {tag, character, skin}; tag '-' drops the player."""
  overrides = {}
  if OVERRIDES.exists():
    with open(OVERRIDES, newline='', encoding='utf-8') as f:
      for row in csv.DictReader(f):
        overrides[row['form_tag'].strip()] = {k: (v or '').strip() for k, v in row.items()}
  return overrides


def players_from_form(form_path):
  """Turn a form export (CSV or TSV) into a list of (tag, character, skin)."""
  text = Path(form_path).read_text(encoding='utf-8-sig')
  dialect = 'excel-tab' if '\t' in text.splitlines()[0] else 'excel'
  rows = list(csv.reader(text.splitlines(), dialect=dialect))
  header = [h.lower() for h in rows[0]]
  try:
    tag_col = next(i for i, h in enumerate(header) if 'tag' in h)
    answer_col = next(i for i, h in enumerate(header) if 'character' in h)
  except StopIteration:
    sys.exit(f'{form_path}: could not find the tag and character columns in the header')

  overrides = read_overrides()
  used_overrides = set()
  # Responses are in time order, so a later answer replaces an earlier one for
  # the same tag and character; the player keeps their first place in the list.
  players = {}
  for line_number, row in enumerate(rows[1:], start=2):
    if len(row) <= max(tag_col, answer_col) or not row[tag_col].strip():
      continue
    form_tag = row[tag_col].strip()
    parsed = parse_answer(row[answer_col])
    if parsed is None:
      warn(f'line {line_number}: could not read the answer {row[answer_col]!r} from {form_tag}')
      continue
    tag, (character, skin) = form_tag, parsed

    override = overrides.get(form_tag)
    if override:
      used_overrides.add(form_tag)
      if override['tag'] == '-':
        continue
      tag = override['tag'] or tag
      character = override['character'] or character
      skin = override['skin'] or skin

    players[(tag.lower(), character)] = (tag, character, skin)

  for form_tag in overrides.keys() - used_overrides:
    warn(f'override for {form_tag!r} matched no form response')
  return list(players.values())


def read_players():
  with open(PLAYERS, newline='', encoding='utf-8') as f:
    return [tuple(c.strip() for c in row[:3]) for row in csv.reader(f) if len(row) >= 3]


def write_players(players):
  old = {(t.lower(), c): (t, c, s) for t, c, s in read_players()} if PLAYERS.exists() else {}
  new = {(t.lower(), c): (t, c, s) for t, c, s in players}
  for key in new.keys() - old.keys():
    print(f'  added    {",".join(new[key])}')
  for key in old.keys() - new.keys():
    print(f'  removed  {",".join(old[key])}')
  for key in new.keys() & old.keys():
    if new[key] != old[key]:
      print(f'  changed  {",".join(old[key])} -> {",".join(new[key])}')
  with open(PLAYERS, 'w', newline='', encoding='utf-8') as f:
    csv.writer(f, lineterminator='\n').writerows(players)


# --------------------------------------------------------------------- images

_fonts = {}


def font(size):
  if size not in _fonts:
    _fonts[size] = ImageFont.truetype(str(FONT_PATH), size)
  return _fonts[size]


def _drawn(fnt, text):
  """The pixels of text drawn on its own, to compare one glyph with another."""
  image = Image.new('L', (2 * FONT_SIZE, 2 * FONT_SIZE))
  ImageDraw.Draw(image).text((0, 0), text, 255, font=fnt)
  return image.tobytes()


_MISSING = _drawn(font(FONT_SIZE), '\ue000')  # a private-use code point: never in the font


def drawable(name):
  """Drop any character the font has no glyph for (it would draw as a box)."""
  kept = ''.join(ch for ch in name if ch.isspace() or _drawn(font(FONT_SIZE), ch) != _MISSING)
  return ' '.join(kept.split())


def text_width(words, size):
  return sum(font(size).getlength(w) for w in words) + size * WORD_GAP * (len(words) - 1)


def safe_filename(text):
  return re.sub(r'[/\\:*?"<>|]', '_', text)


def draw_player(name, character, skin):
  path = ASSETS / character / f'{character}_{skin}.png'
  if not path.exists():
    fallback = ASSETS / character / f'{character}_0.png'
    if not fallback.exists():
      warn(f'{name}: no images for character {character!r}, skipped')
      return None
    warn(f'{name}: no image for {character} skin {skin}, used skin 0')
    path = fallback

  image = Image.open(path).convert('RGBA')
  overlay = Image.new('RGBA', image.size, (0, 0, 0, 0))
  ImageDraw.Draw(overlay).rectangle((0, BAND_TOP, SIZE, SIZE), fill=(0, 0, 0, 100))
  image = Image.alpha_composite(image, overlay)
  draw = ImageDraw.Draw(image)

  shown = drawable(name)
  if shown != name:
    warn(f'{name}: the font cannot draw some characters, shown as {shown!r}')

  # The font's own space is too narrow to see, so each word is drawn
  # separately with a wider gap between them.
  words = shown.split()
  size = FONT_SIZE
  while (width := text_width(words, size)) > SIZE:
    size -= 1
  fnt = font(size)

  bbox = draw.textbbox((0, 0), ''.join(words), font=fnt)
  x = (SIZE - width) // 2
  y = BAND_TOP + (40 - (bbox[3] - bbox[1])) // 2
  for word in words:
    draw.text((x + 6, y + 6), word, (0, 0, 0), font=fnt)
    draw.text((x, y), word, (255, 255, 255), font=fnt)
    x += fnt.getlength(word) + size * WORD_GAP

  out = OUTPUT / safe_filename(f'{character}_{name}.png')
  image.save(out)
  return out


def main():
  parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  parser.add_argument('--form', help='form export (CSV or TSV) to rebuild players.csv from')
  args = parser.parse_args()

  if args.form:
    print(f'Rebuilding {PLAYERS.name} from {args.form}')
    write_players(players_from_form(args.form))

  players = read_players()
  seen = {}
  for tag, character, skin in players:
    key = (tag.lower(), character)
    if key in seen:
      warn(f'{tag} is listed twice as {character} (skins {seen[key]} and {skin}); the later line wins')
    seen[key] = skin

  # Start from an empty folder so players taken off the list don't linger.
  shutil.rmtree(OUTPUT, ignore_errors=True)
  OUTPUT.mkdir()

  made = {}
  for tag, character, skin in players:
    out = draw_player(tag, character, skin)
    if out:
      made[out.name] = out

  with zipfile.ZipFile(OUTPUT / 'tiermaker.zip', 'w') as z:
    for name, path in sorted(made.items()):
      z.write(path, name)

  print(f'\n{len(made)} images from {len(players)} players, {len(warnings)} warnings.')
  print(f'Upload {OUTPUT / "tiermaker.zip"} to TierMaker.')


if __name__ == '__main__':
  main()
