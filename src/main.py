import os
from PIL import Image
from PIL import ImageFont
from PIL import ImageDraw

success_count = 0
failure_count = 0

# if an output directory does not exist, create it
if not os.path.exists('../output'):
  os.makedirs('../output')

with open('players.csv', newline='') as players:
  for line in players:
    player = line.strip().split(',')
    if len(player) < 3:
      continue  # Skip lines that don't have enough data
    name, character_name, skin_name = player[0], player[1], player[2]

    print(f'Processing {name} with character {character_name} and skin {skin_name}')
    
    # Load the character image
    try:
      character = Image.open(f'assets/{character_name}/{character_name}_{skin_name}.png')
    except FileNotFoundError:
      print(f"Character image for {name} not found: assets/{character_name}/{character_name}_{skin_name}.png")
      failure_count += 1
      continue

    # Create a semi-transparent overlay
    overlay = Image.new('RGBA', character.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    overlay_draw.rectangle((0, 300, 400, 400), fill=(0, 0, 0, 100))

    # Composite the overlay onto the character image
    character = character.convert('RGBA')  # Ensure character image is in RGBA mode
    character = Image.alpha_composite(character, overlay)
    
    # Load the font
    fontsize = 80
    font = ImageFont.truetype("assets/warownia-black-narrow.ttf", fontsize)
    
    # Draw the text on the image
    draw = ImageDraw.Draw(character)

    # The font's own space is too narrow to see, so draw each word
    # separately with a wider gap between them
    words = name.split()

    def text_width(font, fontsize):
      return sum(font.getlength(w) for w in words) + fontsize * 0.25 * (len(words) - 1)

    while (width := text_width(font, fontsize)) > 400:
      fontsize -= 1
      font = ImageFont.truetype("assets/warownia-black-narrow.ttf", fontsize)

    text_bbox = draw.textbbox((0, 0), ''.join(words), font=font)
    text_height = text_bbox[3] - text_bbox[1]

    xoffset = (400 - width) // 2
    yoffset = 300 + (40 - text_height) // 2

    x = xoffset
    for word in words:
      draw.text((x+6, yoffset+6), word, (0, 0, 0), font=font)
      draw.text((x, yoffset), word, (255, 255, 255), font=font)
      x += font.getlength(word) + fontsize * 0.25
    
    # Save the modified image
    character.save(f'../output/{character_name}_{name}.png')

    success_count += 1

print(f'Processing complete: {success_count} successes, {failure_count} failures.')
