# Presentation outline (about 9 minutes, then questions)

The defence is 15 minutes including questions: about 9 minutes of talk and live demo, then questions.
This outline follows the motion deck of T-091 ([`deck/`](deck/), built by
[`scripts/docs/build_deck.py`](../../scripts/docs/build_deck.py); how to build and present it:
[`README.md`](README.md)). One message per slide. Every number on a slide is in the report
([`docs/report/report.md`](../report/report.md)); `scripts/docs/deck_facts.py` checks it.

The Bulgarian slide text and the **speaker notes** live in one file,
[`deck/copy.bg.json`](deck/copy.bg.json): the deck, the speaker view (key S), the PDF and the `.pptx`
all read it. Questions and answers: [`qa.md`](qa.md). What is real and what is simplified:
[`real-vs-simplified.md`](real-vs-simplified.md).

The deck describes model 0.3-provisional (`config/spread_model-0.3.yaml`), before the calibration. The
comparison of the two engines (speed and equality), the web app timings and the eleven planned Kresna
runs were measured on 0.2-provisional, which gives the same results. Since 24 December 2026 the live
model is 0.4-calibrated ([`calibration.md`](../model/calibration.md)).

| # | Slide | Message | What moves | Time |
|---|-------|---------|------------|------|
| 0 | Title | The project, the author, the school, the supervisor, the category | The probability map over the relief | 0:15 |
| 1 | Opening | Where would a fire in Bulgaria go? | The Kresna relief under a moving light; an ember lands at the demo ignition and one real member of the ensemble spreads | 0:20 |
| 2 | The problem | Wind and terrain decide, and that is hard to picture | The view moves to the 2017 scar; its outline draws itself; 2 175 ha counts up | 0:40 |
| 3 | One fire is not an answer | One simulated fire is one possible outcome, so we run 500 and count | Member 0, then member 1 in another shape; 48 real members; they pour into the probability map | 0:45 |
| 4 | The model | A burning cell tries its 8 neighbours; wind and slope change the odds | A 3 × 3 block; the formula assembles; the wind rises to 6 m/s and p goes 0.135 to about 0.21; uphill and downhill | 1:00 |
| 5 | Live demo | Point, wind, map | The app's three steps fill in turn; switch to the app (key D: the in-deck simulation) | 1:45 |
| 6 | Distributed system | Web, REST API, queue and workers, joined only by contracts | A job travels to the queue; two workers claim jobs with SKIP LOCKED; one disappears and its job returns (an illustration; the real site has three workers, shown live on `/cluster`) | 0:50 |
| 7 | Stack | Four parts, each in its own language, with its own tests | The parts with their languages and tools; lines of code per language | 0:25 |
| 8 | CPU first, then GPU | The GPU computes the same model, faster | The two engines' maps fill side by side; 15 / 15 equal; a planted 5 % error is caught (0.16 to 0.23); 9.8 to 13.4× on synthetic landscapes; 241 s against 2,172 s | 1:00 |
| 9 | Kresna 2017 | A poor comparison, not a validation | Our map, then the real scar beside it; the gap of about 1 km; Jaccard 0.00, 0.11, 0.23 | 1:00 |
| 10 | Engineering | Tested, secured, standard | 76, 155, 152 and 58 test definitions count up; security and standards | 0:30 |
| 11 | Limits | Said before the jury asks | What the model does not do; what comes next | 0:30 |
| 12 | Thanks | Questions | The opening fire burns out; QR code to the repository | 0:15 |
| | **Total** | | | **9:15** |
| B1 to B3 | Backup | Limits in detail; real and simplified; the fit to the 2017 scar | | |

## What to say, in short (the full notes are in `copy.bg.json`)

1. **Opening.** A browser tool that shows where a wildfire in Bulgaria would likely spread, for a chosen
   ignition point and wind. What they see is the real Kresna terrain and one fire from our engine.
2. **The problem (report 1).** The 2017 Kresna fire, 2,175 ha by our Sentinel-2 reconstruction. Say it
   is an educational model, not an operational forecast.
3. **One fire is not an answer (report 2).** Same conditions, other random numbers, another shape. 500
   fires, counted per cell: 350 of 500 is 0.70, under this model. Every run can be repeated exactly.
4. **The model (report 2, appendix A).** 30 m cells, eight neighbours, fuel, wind and slope. Grass on
   flat ground in calm air: 0.135; with 6 m/s toward the neighbour, about 0.21.
5. **Live demo ([`docs/demo.md`](../demo.md)).** The step-by-step script, with the time slider, is in the notes. Kresna, ignition in forest near the centre, 6 m/s toward
   225°. If the network fails, key D runs the in-deck simulation (a browser copy of the model, labelled
   as such; checked to match the engine on 20 members).
6. **Distributed system (report 4.4).** REST API, a queue in PostgreSQL, workers claiming runs with
   `SELECT … FOR UPDATE SKIP LOCKED`, a lock deadline that returns a lost run to the queue. Three real
   workers (Homelab CPU, Homelab GTX 1660, Laptop RTX 5050); open `/cluster` before the defence and say
   only what shows there.
7. **CPU first, then GPU (report 4).** The CPU engine is the reference; 15 runs, difference 0, on two GPUs;
   the test can fail. Say: this proves the GPU computes the same model, not that the model is right.
8. **Kresna 2017 (report 6).** Jaccard 0.00 at 0.5 from the assumed point; best of eleven 0.11; 0.23 only
   when fitted after seeing the scar. Say "a poor comparison, not a validation"; never quote 0.11 or 0.23
   as an accuracy.
9. **Engineering (report 8).** The four test counts (definitions in the source, `docs/testing.md`, 2 December); security measures; standards.
10. **Limits (report 2, 9).** Provisional parameters, one constant wind, no embers or crown fire, an
    assumed fuel table; scenarios, not forecasts. Next: a fair test, weather, embers, a real fuel map.
11. **Thanks.** The code is open; questions.
