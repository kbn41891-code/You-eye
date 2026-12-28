# What 2.5 adds
- **Heads on bodies**: the live face is given its measured depth, rounded hair, a back and the body's own neck (`page/site/body/fig.js`, `roundHead`). Short hair ends at the nape; background above cropped hair is removed.
- **Solid bodies and things**: arms, hands and legs are pushed out of the body, the other person, and benches, tables and boxes (`solid`, `crate`). Touches aim at the other person's measured surface (`onto`). `figure/tclip.js` and `act/tbox.js` measure it.
- **People**: 175 new adults aged about 27-46 (590 in all). Random picks favour people under 46.
- **Light**: coloured and one-sided light corrected in every portrait (`page/people-tools/`). 24 that could not be saved are no longer offered, but still load for anyone who kept one.
- **Build**: body weight follows how full the face is (`build.py`); everyone is about 7.5-8 heads tall.
- Known: 40 of 1,240 sampled moments in recorded moves still have an arm or leg more than 2 cm into the body.
- Cooking happens at the front of the stove; ovens, fridges and boxes open instead of being squashed; one camera scale for everybody.
- `act/tbox.js`: 1,134 moments over every job, none with a hand, arm or leg inside a solid thing.
