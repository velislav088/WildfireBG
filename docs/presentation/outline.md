# Presentation outline (13 minutes plus questions)

Written from the report ([`docs/report/report.md`](../report/report.md)). One message per slide.
Speaker notes are in plain language. Every fact is in the report; the section is named after each
note. Questions and answers: [`qa.md`](qa.md). What is real and what is simplified:
[`real-vs-simplified.md`](real-vs-simplified.md). The slides themselves are built separately (M-12).

| # | Slide | Message | Time |
|---|-------|---------|------|
| 1 | Title | WildfireBG: where would a fire in Bulgaria likely spread? | 0:30 |
| 2 | Problem | Wind and terrain decide where a fire goes, and that is hard to picture. | 1:00 |
| 3 | What it does | Click, set the wind, get a burn-probability map. | 1:00 |
| 4 | The model | Each burning cell tries to ignite its 8 neighbours; wind and slope change the odds. | 1:30 |
| 5 | Ensemble | 500 random fires, counted per cell, give a probability. | 1:00 |
| 6 | Architecture | Engine, API and web, connected only by written contracts. | 1:00 |
| 7 | CPU first, then GPU | The simple CPU engine is the reference; the GPU must match it. | 1:30 |
| 8 | Speed | The GPU is 9.8 to 13.4 times faster than one CPU thread. | 0:45 |
| 9 | Live demo | Kresna Gorge, wind 6 m/s, run, read the map. | 2:00 |
| 10 | Validation | A first comparison with the real 2017 Kresna fire overlaps poorly; we show it as it came out. | 1:15 |
| 11 | Limits | What the model does not do, said before the jury asks. | 1:00 |
| 12 | Close | An honest, repeatable, fast educational tool; what comes next. | 0:30 |
|   | **Total** | | **13:00** |

## Speaker notes

**1. Title.** "WildfireBG is a browser tool that shows where a wildfire in Bulgaria would likely spread,
for a chosen ignition point and wind."

**2. Problem (report 1).** Fires in Bulgaria spread through steep terrain and mixed forest, shrub and
grass, and the wind can turn them within hours. People learning how fires behave rarely have a tool
that shows *where* a fire is likely to go and *why*. Users we have in mind: fire planners and trainees,
as a learning aid; the public; and this jury. Say clearly: it is **not** an operational forecast.

**3. What it does (report 1).** Show Figure 2. The user clicks an ignition point and sets wind speed and
direction. The result colours each cell by the share of simulated fires in which it burned: yellow is
almost always, purple is rarely, and no colour means never.

**4. The model (report 2, appendix A).** The map is a grid of 30 m cells. Each cell is unburned,
burning or burned. In every step, each burning cell tries to ignite each unburned neighbour with a
probability *p*. *p* starts from the fuel (grass ignites more easily than forest), goes up when the wind
blows toward the neighbour and when the neighbour is uphill, and goes down otherwise. Example: grass on
flat ground in calm air, p = 0.135 per step; with a 6 m/s wind blowing straight toward it, about 0.21.

**5. Ensemble (report 2).** One simulated fire is one possible outcome; with other random numbers it
takes another shape. So we run 500 of them and count: a cell that burned in 350 of 500 has probability
0.70. Important wording: "under this model and these assumptions", not "in reality". Every random
number is computed from the seed and the position, so any run can be repeated exactly.

**6. Architecture (report 3, Figure 1).** Three parts. The engine (C++17) does the simulation. The API
(Python, FastAPI) checks the request, turns the click into a grid cell, picks the seed and queues the
run in PostgreSQL; a worker runs the engine. The web app (React and Leaflet) shows the map and the
overlay, in English and Bulgarian. The parts only talk through written contracts.

**7. CPU first, then GPU (report 4).** A random, parallel GPU program is hard to debug without a known
right answer, so the simple CPU engine was built first as the reference. The GPU engine runs one thread
per burning cell per simulated fire. The test: five scenarios, three seeds each, the GPU map must be
within 0.01 of the CPU map in every cell. Result: identical in all 15 runs, maximum difference 0. And
the test can fail: a deliberate 5 % error in the GPU wind factor gave differences of 0.16 to 0.23.
Say: "This proves the GPU computes the same model. It does not prove the model is right."

**8. Speed (report 4).** 512 × 512 cells, 500 fires, 400 steps: 9.8 to 13.4 times faster on an RTX 5050
laptop GPU than on one CPU thread. In the app the user waits 4.4 s instead of 8.5 s on the Kresna
tile, because the queue, the network and drawing take time too. Be honest: a multi-threaded CPU engine
would narrow the gap; we did not build one.

**9. Live demo ([`docs/demo.md`](../demo.md), scenario 1 and 2).** Kresna Gorge, ignition in forest
near the centre, 6 m/s toward 225°. Point out the gradient and that the east edge follows the Struma
valley, where there is little forest. If time allows, change the wind to 12 m/s toward east and show the
shape turn. Fallback if the network fails: the stack runs locally; screenshots are in `docs/demo/`.

**10. Validation (report 6).** The test case is the real Kresna Gorge fire of 24–30 August 2017. We
rebuilt its burned area from two Sentinel-2 satellite images, before and after the fire: 2,175.6 ha.
A published study of the same fire found 2,111 ha with the same method, and agrees with us within
about 3 % at each threshold. Then we compared our probability map with that burned area, in eleven
runs whose settings were written down before running them. The result is poor, and we show it as it
came out. From the assumed ignition point near the village of Mechkul, with 6 m/s wind toward 225°,
the overlap (Jaccard index) is 0.00 at the 0.5 threshold; the best of the eleven runs reaches 0.11.
The predicted area is of the right order (about 2,700 to 3,200 ha against 2,175 ha observed) but in
the wrong place: the assumed ignition cell is about 1 km outside the real scar. We did not know the
real ignition point or the wind, we have one fire, and we changed no parameter to improve the score.
**Say "a poor comparison, not a validation". Do not call the model validated, and do not quote 0.11
as an accuracy.**

**11. Limits (report 2).** Parameters are provisional, not fitted to real fires. One constant wind, no
weather data. A step is about 12 seconds, a rough scale from one grass model, not a calibrated amount of time. No embers jumping ahead and no crown fire.
The fuel map comes from a land-cover map through an assumed table. Small parameter changes can switch a
fire from dying out to filling the map. These are scenarios, not forecasts.

**12. Close (report 9).** What we have: a repeatable, fast, honest tool with real Bulgarian terrain.
Next: a fair test with a surveyed ignition point and a wind record, weather that changes over time, embers and crown fire, a real fuel map,
and more Bulgarian areas. Then: "Thank you; questions."
