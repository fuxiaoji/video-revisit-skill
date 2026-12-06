# Long-video workflows

These examples use public-source videos evaluated in the MiniMax M3 six-turn reading study. Supply a local copy you have permission to use. The commands create evidence locally. The reported responses came from actual hosted calls.

The matching [recorded runs](demo-records/) contain the actual answer, reported usage and PTS references. The release review bundle supplies the matching evidence snapshots for local review; the commands below regenerate local packs.

## Lecture notes with original board evidence

The source is a [47-minute mathematics lecture](https://www.math.stonybrook.edu/Videos/HodgeTheory/20170816_4_Greer.mp4). Ask for the major sections, then ask which model the lecturer introduces around 03:25. MiniMax identified the **Weierstrass model**. The center observation decoded at 205.267 seconds.

```sh
jointhd overview lecture.mp4 --profile balanced
jointhd inspect lecture.mp4 --start 03:22 --end 03:28
```

## Follow the order of an instructional process

The source is a [34-minute coffee preparation video](https://www.youtube.com/watch?v=lVeNTofDB2k). In the evaluated session, the Atlas16 evidence recovered the order **manual espresso, piccolo latte, dirty chai, Vienna coffee**. The single-page uniform and archived upstream inputs both led to an incorrect order for this example. The atlas preserves additional original observations that the host can read or open.

```sh
jointhd ask coffee.mp4 "In what order are manual espresso, piccolo latte, dirty chai, and Vienna coffee demonstrated?" --profile atlas16
```

## Read a software interface at a specific time

The source is an [11-minute impedance measurement tutorial](https://scdn.rohde-schwarz.com/ur/web/video/products/test-and-measurement/essentials-test-equipment/impedance-measurements-with-rands-lcx200-and-mfia-application-video-rohde-schwarz_200_97626_1080p_9.mp4). Around 04:54 the presentation moves to a software interface demonstration. The evaluated native observation decoded at 293.840 seconds; all three study methods answered correctly when given the same short window.

```sh
jointhd inspect measurement.mp4 --start 04:51 --end 04:57
```

## Compare two recurrences

A [51-minute art video](https://www.youtube.com/watch?v=GLW9omJfAdk) contains two different artworks around 36:47 and 47:58. The recorded model identified their distinct subjects after seeing both original observations. A repeated dictionary identifier is a retrieval cue. Ask the host to compare the two images before making an identity claim.

```sh
jointhd inspect artwork.mp4 --start 36:46 --end 36:48
jointhd inspect artwork.mp4 --start 47:57 --end 47:59
```

## Keep reading a nearly two-hour video

Index a [complete 114-minute video](https://www.youtube.com/watch?v=5dZ_lvDgevk) once. The study used the same index across overview, chapter, question, comparison, and detail. This example returned an original observation at 4319.582 seconds.

```sh
jointhd index long.mp4
jointhd overview long.mp4 --profile atlas16
jointhd inspect long.mp4 --start 01:11:57 --end 01:12:01
```

# Complete programming lecture

The [Harvard CS50 C lecture](https://cs50.harvard.edu/x/2026/weeks/1/) has a 150.3-minute full original. The lecture page links to the MP4 and English captions. The local study run generated two overview images, three caption-led original candidates, and two timestamped comparison observations from the same index.

```sh
python -m pip install .
jointhd --notes lecture1.srt study lecture1-360p.mp4 --state cs50-study.json --output overview.json
jointhd --notes lecture1.srt study lecture1-360p.mp4 --state cs50-study.json --task chapter --start 2251 --end 2258 --output chapter.json
jointhd --notes lecture1.srt study lecture1-360p.mp4 --state cs50-study.json --task find --question "Which C function does the displayed CS50 manual address document?" --output find.json
jointhd --notes lecture1.srt study lecture1-360p.mp4 --state cs50-study.json --task compare --start 2254 --end 8454 --output compare.json
jointhd --notes lecture1.srt study lecture1-360p.mp4 --state cs50-study.json --task detail --start 6761 --end 6765 --output detail.json
jointhd --notes lecture1.srt study lecture1-360p.mp4 --state cs50-study.json --task evidence --start 6761 --end 6765 --output native.json
```

The lab's matched MiniMax reading of the same source answered the manual question with `printf`. It misread the argument to `meow` as 4. The original frame at 6763.000 seconds shows `meow(3)`. The same-index local run took 1.57 seconds for the first pack and 0.18 seconds for native evidence. The installed command can be used inside a visual host by opening the output images in order. Append `--answer` on model-assisted turns to record usage from an independently configured provider. The six-turn hosted comparison and the local commands use different follow-up packet layouts.

The published evidence map additionally records Atlas16 cell T13 at **6951.208 s** (PTS 85,416,448). Use the saved pack and the same source to open the original observation. The returned image file appears in `evidence[].original`. A local expansion makes zero API calls.

```sh
jointhd --samples 96 overview lecture1-360p.mp4 --profile atlas16 --output atlas.json
jointhd --samples 96 expand lecture1-360p.mp4 T13 --pack atlas.json --occurrence 1 --output t13.json
```

