# Sound sources

All sounds of the mod are built by `tools/gen_sounds.py` from short excerpts of real recordings. The excerpts are in `tools/sfx_src`.
The recordings are sound effects from the USC Cinema / Sunset Editorial collections, published on the Internet Archive under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) according to each item's page (read on 2 January 2027).

None of them is a recording of a real grappler: they are latches, steel, canvas, air, a pump motor and so on, chosen and mixed to fit each part.
Nothing was taken from YouTube.

**The "voice" of version 2.3.** The net sound held a quarter of a second with a clear pitch of 200 Hz, as long and as high as a spoken vowel, and the
hinge squeak had such parts as well. Several of the old tapes also start with somebody announcing the take. For 2.4 every excerpt was cut again
from a place without any of that, and `tools/check_sounds.py` measures each file: no voiced part and no steady tone from 150 to 1400 Hz longer than
0.07 s. This is a measurement; how the sounds are in the game is for a listener to judge.

| Excerpts | Recording | Internet Archive item |
|---|---|---|
| click_a, click_b | MECHClik_Metal clicks; several takes_CS_USC | [SSE_Library_MECHANICAL](https://archive.org/details/SSE_Library_MECHANICAL) |
| case_latch | R18-26-Open and Close Latches on Wooden Case | [Red_Library_Machines_2](https://archive.org/details/Red_Library_Machines_2) |
| zip_a, zip_b | R23-47-Zipper being Zipped | [Red_Library_Machines_2](https://archive.org/details/Red_Library_Machines_2) |
| cabinet_latch | DOORMetl_Elevator doors or large metal cabinet; latches_CS_USC | [SSE_Library_DOORS](https://archive.org/details/SSE_Library_DOORS) |
| oil_hiss | R17-35-Steam or Compressed Air | [Red_Library_Air_Industry](https://archive.org/details/Red_Library_Air_Industry) |
| air | R17-01-Pressurized Air | [Red_Library_Air_Industry](https://archive.org/details/Red_Library_Air_Industry) |
| steel_hit_a, steel_hit_b | METLImpt_Metal hits against metal; foley_CS_USC | [SSE_Library_METAL](https://archive.org/details/SSE_Library_METAL) |
| scrape | METLFric_Sliding metal scrapes_CS_USC | [SSE_Library_METAL](https://archive.org/details/SSE_Library_METAL) |
| chain | R26-19-Foley Chains | [Red_Library_Foley_Props_4](https://archive.org/details/Red_Library_Foley_Props_4) |
| canvas_a, canvas_b | R17-26-Canvas Bag | [Red_Library_Foley_Props_1](https://archive.org/details/Red_Library_Foley_Props_1) |
| cloth | R26-10-Shaking Heavy Cloth | [Red_Library_Foley_Props_3](https://archive.org/details/Red_Library_Foley_Props_3) |
| coupling | TRNMech_Freight train car bumps & couples; steam_CS_USC | [SSE_Library_TRAINS](https://archive.org/details/SSE_Library_TRAINS) |
| whip_crack | R21-43-Whip Cracks | [Red_Library_Weapons_Misc](https://archive.org/details/Red_Library_Weapons_Misc) |
| ratchet | R18-01-Large Ratchet Turn and Spin | [Red_Library_Tools](https://archive.org/details/Red_Library_Tools) |
| pump_motor | G40-05-Electric Motor with Hiss | [GOLD_TAPE_40_Motors](https://archive.org/details/GOLD_TAPE_40_Motors) |
