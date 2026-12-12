# Lethal League Blaze tier list image generator

Makes a picture for each player: their main character in their chosen skin,
with their tag written across the bottom. Upload the pictures to TierMaker to
make a community tier list.

Thanks biscuit for making the character pictures!

## Setup

You need Python and the Pillow library:

```
pip install Pillow
```

## Making the pictures

From the repo folder, run:

```
python src/main.py
```

The pictures appear in the `output` folder. There's also a
`tiermaker.zip` in there with all of them, ready to upload to TierMaker.

## Adding new players from the Google Form

1. In the form's responses sheet, choose **File → Download → Comma-separated
   values (.csv)**.
2. Run the script with that file:

   ```
   python src/main.py --form "path/to/the/downloaded/file.csv"
   ```

3. Read what it prints. It lists who was added, removed or changed, and warns
   about anything it couldn't handle.

The player list lives in `src/players.csv`, one player per line:
`tag,character,skin number`. The form option builds this for you, but you can
also edit it by hand.

If someone answers the form more than once, their newest answer counts. If
they pick a different character the second time, they get a picture for
each.

## Fixing form answers

Sometimes an answer needs fixing: a typo in a tag, a note typed into the tag
box, or someone who shouldn't be on the list. Add a line to
`src/overrides.csv` with the tag exactly as it was typed in the form, then
what it should be instead. Leave a column empty to keep what they answered.

```
form_tag,tag,character,skin
juni (i want to get on there as jet),juni,,
Dr. P (lingo),plingo,,
SomeoneToLeaveOut,-,,
```

A tag of `-` leaves that answer out of the list.

## Warnings you might see

- **No image for a skin.** There are no pictures for skin 8 (Noise Clone)
  yet, so those players get the default skin instead.
- **The font can't draw some characters.** Emoji and some other characters
  aren't in the font, so they're left out of the name.
- **A player is listed twice.** The same tag and character appear twice in
  `players.csv`; the later line is used.
- **An override matched nobody.** A line in `overrides.csv` doesn't match any
  tag in the form, usually because of a typo.
