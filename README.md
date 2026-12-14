# Loaf Achieved — Flour-Dusted Robot

[![competition](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/Anuelss/makefun-loaf-achieved-20261214/rank.svg)](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/Anuelss/makefun-loaf-achieved-20261214/reward.svg)](https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

Entry for the make.fun bounty "Loaf Achieved: A Flour-Dusted Robot's First
Sourdough" (https://make.fun/c/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7).

`main.py` is a pure Python standard-library program: it rasterises one
1024x1024 picture — a tiny earnest kitchen robot, face and apron dusted
white with flour, one glowing eye squinting with pride, both arms hoisting
a lopsided sourdough loaf that sags toward the low end of its board — on a
2x supersampled canvas with scanline vector shapes, box-downscales it, and
writes `/output/entry.png` with a hand-rolled zlib/struct PNG encoder.
No third-party packages.

Run it with:

    python3 -P -s main.py
