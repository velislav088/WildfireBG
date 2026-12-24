# Likely questions and short answers

For the maintainer. Every answer uses only facts from the report or the files it cites; the source
is in brackets. If a question goes beyond this list, "we have not measured that" is a correct answer.

These answers describe model 0.3-provisional (`config/spread_model-0.3.yaml`), as the report does. The
comparison of the two engines (speed and equality), the web app timings and the eleven planned Kresna
runs were measured on 0.2-provisional, which gives the same results. Since 24 December 2026 the live
model is 0.4-calibrated (`docs/model/calibration.md`).

## The three standard questions

1. **What does it solve?** It shows where a fire is likely to spread from a chosen ignition point,
   under a chosen wind, on real Bulgarian terrain, as a probability map. It is for learning and
   discussion, not an operational forecast. (Report 1.)
2. **How does it solve it?** A stochastic cellular automaton: each burning cell tries to ignite its 8
   neighbours, with odds set by fuel, wind and slope. 500 random runs are counted per cell. A C++
   engine, CUDA on the GPU, behind a job API and a map app. (Report 2 and 3.)
3. **Where is it used?** It is not in operational use. It *could be used* to teach fire planners and
   trainees, and to show the public how wind and terrain shape spread. (Report 1.) Do not claim users
   we do not have.

## The model

4. **Is this a real fire model like FARSITE or Rothermel?** No. It is an educational approximation of
   surface fire spread on a grid. (Report 2.)
5. **What does "probability 0.70" mean?** The cell burned in 70 % of the 500 simulated fires, under
   this model and these assumptions. It is not the real-world chance of burning. (Report 2.)
6. **Where do the parameters come from?** One file, `config/spread_model-0.3.yaml`, model version
   0.3-provisional. They were chosen to give a readable demonstration and are not fitted to real fires.
   (Report 2.)
7. **How does wind work in the model?** The chance of igniting a neighbour is multiplied by
   exp(0.07 × wind speed × cos angle): higher toward the neighbour the wind blows to, lower against
   it. At 6 m/s, grass ignites with about 0.21 per step downwind, 0.135 in calm air, about 0.09 upwind.
   (Report 2, appendix A.)
8. **And slope?** Multiplied by exp(1.5 × tan slope): uphill raises the chance, downhill lowers it.
   Slopes above 60° count as 60°. (Appendix A.)
9. **How long is one step in real time?** About 12 seconds, as a rough estimate. It comes from the
   published grass model of Cheney, Gould and Catchpole (1998) at wind of 3 to 12 m/s: at 12 s per step the
   model's head-fire speed differs from the published one by 0, +18 and -14 % at 3, 6 and 12 m/s. That
   assumes 30 °C and 30 % humidity, flat ground and 30 m cells; under other weather the implied step runs
   from about 8 to 25 s, so the scale is good to about a factor of two. It does not hold in calm air
   (340 s) and is not checked for shrub or forest: for Kresna Gorge the 400 steps show 80 minutes for a
   fire that really lasted days. The app always shows the time with "≈" and next to the step, and never
   as a forecast. The parameters are still not calibrated. (Appendix A, ADR-0023.)
10. **What does the model leave out?** Embers jumping ahead (spotting), crown fire, wind over
    terrain, weather that changes over time, fuel moisture per cell. (Report 2.)

## Randomness

11. **If it is random, why is the result the same every time?** Each random number is computed from
    the seed, the simulated fire, the step, the cell and the neighbour. The same seed gives the same
    map, byte for byte on the same compiler and platform, which is tested. (Report 2, ADR-0013.)
12. **Who picks the seed?** The API, on the server. It is recorded with the run, so any run can be
    repeated. (Appendix A, `docs/api.md`.)

## CPU, GPU and equivalence

13. **Why a GPU?** The work is many small, identical, independent tasks: the 500 fires never interact,
    and every burning cell does the same short calculation. A GPU runs thousands of these at once.
    (Report 4.)
14. **Why build a CPU version first?** A random, parallel GPU program is hard to debug without a known
    right answer. The CPU engine is that reference. (Report 4, ADR-0008.)
15. **How do you know the GPU is right?** Five scenarios (flat, wind, slope, mixed fuel, the Kresna
    tile), three seeds each, 500 fires. The rule was a difference of at most 0.01 per cell. Result: 0
    in all 15 runs. (Report 4.)
16. **Could that test ever fail?** Yes. A deliberate 5 % change to the GPU wind factor produced
    differences of 0.16 to 0.23, which the test catches. (Report 4.)
17. **Does "the GPU matches the CPU" mean the model is accurate?** No. It means both compute the same
    model. Two engines that agree can both be wrong; that is what validation checks. (Report 4.)
18. **How much faster is the GPU?** 9.8 to 13.4 times faster than one CPU thread, on 512 × 512 cells,
    500 fires, 400 steps, on an RTX 5050 laptop GPU. (Report 4.)
19. **Why does the app only feel about twice as fast?** The user also waits for the queue, polling and
    drawing: 4.4 s against 8.5 s on the Kresna tile, while the engine itself took 1.26 s against
    6.95 s. (Report 4.)
20. **Would a multi-threaded CPU engine be as fast?** It would narrow the gap. We did not build or
    measure one. (Report 4.)
21. **Does it run on older GPUs?** Yes, on the one we tested. The same GPU tests pass on a GTX 1660
    (sm_75) under Linux, and all 15 equivalence runs match the CPU exactly there too. On that machine
    the GPU is 17.2 to 19.9 times faster than one thread of its Intel Core i5-9400F; that ratio is
    against a slower CPU, so it does not mean the older card is the faster one. Two GPUs were tested,
    no more. (Report 4, appendix C.)

## Data and validation

22. **What data does it use?** Copernicus DEM for elevation and slope, Copernicus land cover (2019)
    for fuel classes, on a 512 × 512 grid of 30 m cells around Kresna Gorge. (Report 5.)
23. **Is the fuel map real?** The land cover is real data. Turning land-cover classes into fuel
    classes is our assumption, because no verified fuel map for Bulgaria is available. The land
    cover's effective resolution is about 100 m. (Report 5.)
24. **Is the model validated?** No. We ran a first comparison with the Kresna fire of 24–30 August
    2017, whose burned area we rebuilt from Sentinel-2 images (2,175.6 ha), and it overlaps poorly.
    From the assumed ignition point, with 6 m/s wind toward 225° and 400 steps, the overlap (Jaccard
    index) is 0.00 at the 0.5 threshold. The best of the eleven runs reaches 0.11. This is a poor
    comparison, not a validation, so every output is still an unvalidated educational estimate.
    (Report 6.)
25. **How do you know your burned area is right?** A published study (Gikov and Dimitrov, 2019) mapped
    the same fire with the same method and got 2,111 ha; at three thresholds our areas are within
    about 3 % of theirs. The threshold itself moves the area by about 400 ha, and it is a satellite
    estimate, not a field survey. (Report 6.)
26. **Why did the comparison come out so poorly?** The predicted area is of the right order (about
    2,700 to 3,200 ha against 2,175 ha observed) but lies in the wrong place: the assumed ignition
    cell is about 1 km outside the real scar, which lies mostly east of it. We did not know the real
    ignition point or the wind. That is a plausible reason, but the experiment cannot separate it
    from model error, so it does not show that the model is right or wrong. One fire is one sample,
    and the observed area itself is uncertain by about 20 percent. The settings of all eleven runs
    were written down before running them, and no parameter was changed to improve the score. A fair
    test needs a surveyed ignition point and a wind record for 24 to 29 August 2017. (Report 6.)
27. **Does the simulated fire move at a realistic speed?** Only roughly, and only for grass. Against
    the published Cheney et al. (1998) grassland model, the speed is plausible at moderate and strong
    wind if one step lasted about 12 s (the scale of model 0.3); the earlier 60 s was 4 to 6 times
    too slow. In calm air
    the simulated fire is fast, and its speed grows weakly with wind. Shrub and forest could not be
    checked, because no published rates could be verified. No parameter was changed. (Report 6.)
28. **Why is the overlay slightly off at the edges?** The overlay is placed from the tile's north-west
    corner, but the UTM grid is turned about 1.4° from true north there, so far edges can be off by up
    to a few hundred metres. (Appendix B.)

## Where it runs

29a. **Where can the jury try it?** At <https://homelab.tail2580a5.ts.net>: the author's home server,
   published through a Tailscale Funnel, with no custom domain. If it is unreachable, the same app runs
   locally with one command. (Report 1 and 7.)
29b. **How many machines compute?** Three workers share one PostgreSQL queue: a CPU worker and a GTX
   1660 GPU worker on the server, and an RTX 5050 GPU worker on the author's laptop over the Tailscale
   network. The `/cluster` page shows which are online; say only what it shows that day. The time to
   take over when a worker disappears has not been measured. (Report 3, `docs/api.md`.)

## Security

29c. **Is the public site safe to open?** There are no accounts, no cookies and no code from users:
   a visitor sends numbers, and the server runs a fixed engine with a fixed configuration. Every
   field is validated and capped, every database query is parameterised, and the browser gets a
   strict Content-Security-Policy, no framing and HSTS. (`docs/security.md`.)
29d. **What stops someone from flooding it?** Three limits: 30 runs per visitor an hour,
   1,800 requests per visitor a minute and at most 100 queued runs; the proxy also cuts off slow
   and oversized requests. Many addresses at once can still fill the queue; there is no firewall
   service in front. (`docs/security.md`, "Known gaps".)
29e. **Do you store personal data?** Only the visitor's IP address, for the rate limit. It is
   replaced with "forgotten" 24 hours after the run ends, and it is in no answer of the API.
   (`docs/security.md`, "Data protection".)
29f. **Is everyone behind the tunnel one visitor?** No. Tailscale Funnel passes the real address,
   and the proxy accepts it only from that hop, so a forged header changes nothing. A whole IPv6
   `/64` counts as one visitor, so changing addresses inside it does not help. (`docs/security.md`.)

## Project and licence

29. **What licence is it under?** The code is GPL-3.0-or-later. The data keep their own licences: the
    land cover is CC BY 4.0, the DEM and Sentinel data are Copernicus free and open data. Credits are in
    `docs/data/ATTRIBUTION.md` and `docs/data/sources.md`. (README, report 5.)
30. **Why are there no user accounts?** They are out of scope for this version: a run needs only an
    ignition point and a wind, so there are no logins. Abuse is limited by a rate limit per client
    address. (Report 1, `docs/api.md`.)
31. **What would you do next?** A fair test of the model: the same comparison with a surveyed
    ignition point and a wind record, then calibration if it shows a clear bias; weather that changes
    over time; embers and crown fire; a real Bulgarian fuel map; more tiles and
    exact overlay placement. (Report 6 and 9.)
