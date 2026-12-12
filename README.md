# Lethal League Blaze tierlist image generator

```
pip install Pillow
python src/main.py
```

This draws an image for every player in `src/players.csv` into `output/`, and
packs them into `output/tiermaker.zip` to upload to TierMaker. The output
folder is emptied first, so players taken off the list don't linger.

## Updating the list from the Google Form

Download the form responses as CSV (or copy them from the sheet into a `.tsv`
file) and run:

```
python src/main.py --form responses.csv
```

This rebuilds `src/players.csv` from the form, prints who was added, removed or
changed, then draws the images. How answers are read:

- `Doombox - 3 Sweet Tooth` becomes `doombox,3`; `Random` becomes `random,0`.
- Tags are trimmed. A later response replaces an earlier one with the same tag
  (ignoring case) and character, so a player can change skin. Picking a
  different character adds a second image.

Fixes that the form can't express go in `src/overrides.csv`, keyed by the tag
exactly as it was typed in the form. Blank fields keep the form's value; a tag
of `-` drops that response.

```
form_tag,tag,character,skin
juni (i want to get on there as jet),juni,,
```

## Warnings

The script warns rather than failing silently when:

- a skin has no image (there are no skin 8 / Noise Clone images): skin 0 is
  used instead
- a name has characters the font can't draw, such as emoji: they are left out
- the same player and character are listed twice: the later line wins
- an override matches no form response

Thanks biscuit for generating the character assets!
