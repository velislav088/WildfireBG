# Wildfire systems in Bulgaria and where WildfireBG fits

18 December 2026 · [Scope and defence brief][issue] · [Repository snapshot][snapshot]

## What to say at the defence

> [EFFIS][danger] can tell us where fire weather is dangerous. [NASA FIRMS][firms] can
> tell us where a satellite detected heat. [WildfireBG][app] lets someone choose a
> starting point and change the wind in a browser. The colour of a cell shows
> [how often it burned in those simulations][output]. We would use that map to
> teach how assumptions change the result. [The Kresna comparison][fit] gives us
> no basis for telling residents when a fire will reach them.

**Has anyone already simulated a Bulgarian fire?** Yes. Researchers tested
[FARSITE around Zlatograd and a coupled fire–weather model near Harmanli][bgtest].
A separate [Wildfire Analyst study, p. 29][kres] describes the 2017 Kresna case.
[WWF Bulgaria's 2025 review, p. 61][ww61] describes limited use of modelling.
The stronger claim that *no Bulgarian service forecasts spread operationally* is
**UNVERIFIED**. The practical gap to test is whether a local team can go from a
[reported detection][relay] to a [repeatable scenario][report] and a
[list of protected sites][reg] during one training exercise.

## Comparison

Each row describes the linked product or function. **Spread** means projecting a fire
front or burned cells forward from an ignition. A forecast horizon, an update interval,
a reporting deadline and a measured delay answer different questions. **UNVERIFIED**
marks a claim the linked evidence could not establish. For software, coverage means
a documented Bulgarian application.

### Danger, detection and mapped damage

[Copernicus Emergency Management Service (EMS) includes EFFIS][eff]. Its
[forest and civil protection users][net] include Bulgaria's National Operations
Centre, which [the interior minister reported uses EFFIS for locations, thermal
anomalies and burned areas][ops]. All three EFFIS rows cover Bulgaria within the
[European service][ops].

| Product and user | What it provides | Spatial detail and Bulgarian coverage | Timing and practical limit | Spread? |
|---|---|---|---|---|
| Copernicus EMS [Rapid Mapping][ems] for authorised emergency users | Maps the affected area on request. | Selected areas per activation, including [Bulgaria in 2024][eg]. Resolution depends on imagery, e.g. [1.5 m SPOT in Sweden, EMSR298][es]. | [Hours to days][ems]. An activation and suitable imagery precede the map. | No for [extent mapping][es]. |
| EFFIS [fire danger forecast][danger] for [forest services][net] | Fire Weather Index (FWI) based on forecast weather. | Europe-wide, about 8 km for ECMWF and 10 km for Météo-France. | [1–9 days ahead and up to 3 days respectively][danger]. Publication delay **UNVERIFIED**. | No. An index describes conditions in a grid cell. |
| EFFIS [active fires][active] for [civil protection][net] | Filters NASA FIRMS detections. Agricultural burns can be screened out. | European view, MODIS 1 km and VIIRS 375 m pixels. | [Usually six updates daily, 2–3 hours after acquisition][active]. Smoke, clouds and small fires can hide a signal. | No. These are detections. |
| EFFIS [burnt areas][burn] for [forest services][net] | Estimates observed scars and land cover affected. | Europe, MODIS 250 m refined with Sentinel-2 at 20 m. About 30 ha is typical. [Some smaller burns are mapped since 2018][burn]. | Daily processing. Final perimeter delay **UNVERIFIED**. [Map dates can differ from ignition and extinction][burn]. | No. Successive outlines record past extent. |
| [NASA FIRMS][firms] for decision makers and [EFFIS][active] | Global thermal anomalies by map, download and alert. | Includes Bulgaria. [MODIS 1 km, VIIRS 375 m][active]. A hot pixel can contain another heat source. | [Within 3 hours of satellite observation globally][firms]. Ignition to observation **UNVERIFIED**. | No for the active-fire feed. |
| [НИМХ (NIMH) readiness maps][met] for resource planners, [developed with ГДПБЗН][ww32] | Recommends a preparedness level using weather and local conditions. | Bulgaria by district and municipality, with [CSV downloads][met]. | [Three days including the map date][met]. Publication delay **UNVERIFIED**. | No. [Readiness supports resource planning][ww33]. |

**Why the distinction matters.** A field fire can be absent from the [filtered EFFIS
layer][active] even when [FIRMS][firms] has a detection. For a field exercise, record
the sensor and observation time, check both feeds and keep the ignition uncertain.
For a historical test, use an [EFFIS scar][burn] as a second estimate of final extent.
It cannot establish the hour a village was reached.

### Bulgarian response, warning and environmental records

| System and user | What it provides | Spatial detail and Bulgarian coverage | Timing and practical limit | Spread? |
|---|---|---|---|---|
| [ГДПБЗН, Fire Safety and Civil Protection][ag] — АИС „Произшествия – ПБЗН“ | Fire service units record incidents and response activity. [Operations staff also monitor EFFIS][ops]. | National incident records, one event at a time. Coordinate accuracy **UNVERIFIED**. | Under the [2021 rules, art. 8(4)][ais], the local unit normally enters its report within an hour **after crews return**. Dispatch latency **UNVERIFIED**. | No for recording. Any separate command-centre spread tool **UNVERIFIED**. |
| [Executive Forest Agency (ИАГ) tower network][heat] and regional forestry operators | Thermal cameras alert operators who can track an observed front. [The agency describes phone and email alerts][relay]. | Local views. [Vrachanski Balkan towers were designed for a 5–15 km radius][range]. Location error and current national coverage **UNVERIFIED**. | [Real-time monitoring][relay], with [staff relaying alarms to fire services][ww35]. End-to-end delay **UNVERIFIED**. | No for camera tracking. |
| [ИАГ fire information system][ww16] for forestry staff, with access for fire and environment authorities | Records forest fires. [WWF found no breakdown by protected status][ww27]. | National forest fire records. Mapping accuracy **UNVERIFIED**. | [Haskovo's 2026 order, items 9–10][hs] requires immediate notification and entry of available data within 24 hours. National entry delay **UNVERIFIED**. | No for the register. |
| [BG-ALERT][alert] for authorised issuers and the public | Sends warnings through operators by Cell Broadcast. [Articles 9, 11 and 21][alert] specify CAP 1.2, delivery and who may issue. | Selected areas across Bulgaria via mobile cells. [Reception depends on network coverage and device settings][reach]. Boundary accuracy **UNVERIFIED**. | [The ministry says nationwide distribution can take minutes][reach]. Time from danger recognition to receipt **UNVERIFIED**. | No. The authority supplies the warning. |
| [Regional environment and water inspectorates (РИОСВ)][dir] — Blagoevgrad example | Staff and the public can consult [Natura 2000 site records, orders, municipalities and areas][reg]. | Regional site records and linked boundaries. National directory, local registers. Boundary accuracy **UNVERIFIED**. | [Spreadsheet dated 17 May 2024][reg]. Update lag **UNVERIFIED**. | No for the register. |

**Who to contact for Kresna.** Start with the [Blagoevgrad inspectorate office][office]
and request the team responsible for Natura 2000. Cite **BG0002003** and ask for the
current boundary, version date and reuse terms. The [inspectorate's site list][reg]
identifies Kresna and links to the designation record. It also points to a European
viewer for boundaries and species information with sensitive data filtered. For a
different region, use the [ministry directory][dir]. Access to an inspectorate feed
of live fire perimeters is **UNVERIFIED** against these [published resources][reg].

### Spread simulators

[FlamMap's basic outputs][basic] include rate and direction at a cell. To follow
an ignition across cells, compare [MTT and FARSITE][mtt]. Source repositories
are available for [Cell2Fire][c2] and [WRF-SFIRE][code]. Open-source status for
the [combined FlamMap and FARSITE application][flam] is **UNVERIFIED**.

| Tool and user | How it simulates spread | Spatial detail | Timing and practical limit | Bulgarian coverage |
|---|---|---|---|---|
| [FARSITE in FlamMap][flam] for fire researchers and analysts | Yes. [Grows a perimeter with changing weather and moisture][mtt]. | [Perimeter point spacing and spread distance are configurable][far]. The [Zlatograd study][bgtest] used 30 m elevation data. | [Finer spacing costs computation][far]. Bulgarian wall time **UNVERIFIED**. | [Researchers prepared landscapes around 15 Zlatograd fires][bgtest]. National deployment **UNVERIFIED**. |
| [FlamMap Minimum Travel Time (MTT)][mtt] for fuel-treatment planners | Yes. Finds fastest paths under fixed weather and fuel moisture. Can estimate burn probability from random ignitions. | [Landscape cell size controls calculations][mtt]. Coarsening from 30 to 60 m can skip cells. | [Manual estimates about 75% less runtime in that example][mtt]. Actual Bulgarian runtime **UNVERIFIED**. | Bulgarian MTT runs **UNVERIFIED**. The [local FARSITE study][bgtest] demonstrates a different method. |
| [Cell2Fire][c2] for landscape management researchers | Yes. Models elliptical growth within cells using spread rates, weather, fuels and terrain. [Repository specifies research use only][c2]. | [Dogrib examples, p. 27][cell] use 100 × 100 m cells. | [Authors describe hours serially versus minutes in parallel for large fires, p. 16][cell]. Local runtime **UNVERIFIED**. | A Bulgarian dataset or operational installation is **UNVERIFIED** in the [project materials][c2]. |
| [WRF-SFIRE][wrf] for fire and atmospheric researchers | Yes. [Wind drives fire and fire feeds heat back into the atmosphere][ana]. | [Santa Ana experiment, pp. 6–8][ana] used a 20 m fire grid and 500 m inner weather grid. | In a [Bulgarian experiment, table 1][bgtest], 120 cores simulated roughly one hour of fire growth per hour of computation. This measures computation only. | [Harmanli-area research case][bgtest], described as WRF-Fire (SFIRE). Exact equivalence to the [current branch][wrf] and national service **UNVERIFIED**. |
| [WildfireBG][app] for [trainees, planners and the public][report] | Yes. [Randomised surface spread from a chosen ignition][model]. | [30 m Kresna cells with about 100 m effective fuel detail][data]. | [Five-run median 0.383 s][bench] for the 0.2 command-line benchmark on synthetic-01, RTX 5050 Laptop, 512 × 512 cells, 500 members, 400 steps, 6 m/s. End-to-end browser latency **UNVERIFIED**. | [Kresna Gorge is the named real tile][tiles], available [after raster preparation][api]. Countrywide on-demand coverage is a [plan][plan]. |

**How well did the local model do?** For Kresna 2017, the project compared
cells with burn probability at least 0.5 against a [Sentinel-2 scar reconstructed
by the project][data]. The [original primary run][test] scored **0.000** on
Jaccard overlap (intersection divided by union). The [best retrospective fit][fit]
scored **0.23** after searching ignition, wind and duration against that scar.
It covered about twice the observed area. The [0.4 calibration][cal] compares
spread speeds with reference models. Neither exercise validates arrival times
for an unseen incident. [Model limitations][limits] include spatially uniform
wind, no spotting and no crown fire.

## Which gaps are worth testing?

Start with the first three exercises below. They combine [the existing browser
simulation][app] with [documented planning priorities][plan]. Each proposed user
is a candidate for a trial. Demand, exclusive reliance on phone calls or
spreadsheets, and the absence of working alternatives in any sector are
**UNVERIFIED**. The linked practices below establish the starting point for
each trial.

| Potential users | Documented practice or constraint | Proposed exercise and check |
|---|---|---|
| Small municipalities and volunteer fire brigades | [Haskovo's order, items 8–13][hs] sets duty rosters, notification and volunteer arrangements. [Forest fire teams rehearse response plans][ww36]. | Run the same ignition twice with the wind reversed. Ask trainees to identify which settlement edge changes exposure and explain why the result is conditional. |
| Protected-area staff and РИОСВ | [Blagoevgrad publishes an XLS site register][reg]. [WWF found that ИАГ records could not separate protected sites][ww56]. | Intersect simulated cells with dated boundaries. Return site codes, affected model area and unmapped area. Check the Kresna code against the register before any demonstration. |
| Farmers and municipal prevention teams | [WWF documents field-to-forest fires and stubble burning][ww58]. [Haskovo calls for checks on agricultural land][hs]. | Compare a field-edge start with a forest start in the same wind. Flag any strip narrower than the [fuel data can resolve][data] and check the land class with the farmer. |
| Wildland–urban interface planners and warning officers | [BG-ALERT uses authorised issuers][alert]. [The model treats urban land as non-burnable][data]. | Show simulated contact with a settlement boundary. Have an officer review a **draft** warning area. Exclude house-level predictions and [live transmission][plan]. |
| Forestry contractors and site supervisors | [Haskovo requires checks on workers in and near forests][hs]. [WWF describes machinery checks and firebreak maintenance][ww36]. | Use a worksite scenario in a safety briefing. Have the supervisor mark missing roads or firebreaks on the map before interpreting it. |
| Agricultural insurers and loss assessors | [Bulstrad lists standing-crop fire cover][bul]. [OZK describes a crop inventory and on-site loss inspection][ins]. | Compare a hypothetical footprint with declared fields. Keep model exposure, observed damage and claim value separate. Test whether the assessor can distinguish them. |
| Electricity network and rail maintenance teams | [WWF reports joint power-line inspections][ww36]. [Haskovo's order, item 7.4][hs], addresses dry grass along railway lines. | Overlay a corridor in a planning exercise. Ask maintenance staff to identify crossings the grid misses. Keep switching and train movement decisions outside the exercise. |

**A test for the hand-off.** Start with a [tower report][relay] or [FIRMS pixel][firms].
Record its timestamp and footprint, then run several plausible starts inside that
footprint. Show which [registered sites][reg] appear in every scenario and which
depend on the assumed start. This is a proposed training workflow. [The roadmap][plan]
treats detection ingestion as optional and excludes sending live BG-ALERT messages.

## What other systems do better

- **Observe actual fires.** [FIRMS][firms], [forestry cameras][heat] and
  [Rapid Mapping][ems] supply observations or mapped damage. [WildfireBG][model]
  needs an ignition assumption. A finer simulation grid cannot verify that start.
- **Support prevention at national scale.** [НИМХ][met] already publishes
  municipal readiness. [INSAIT FireScope][scope] offers fire occurrence risk
  information for Bulgaria in Bulgarian. The [Kresna demonstration][tiles]
  addresses the conditional spread question after choosing a start.
- **Maintain records and reach people.** [ГДПБЗН][ag] records actual incidents,
  [РИОСВ][reg] identifies protected sites and [BG-ALERT][reach] distributes
  warnings. A [planned Common Alerting Protocol (CAP) export][plan] is a file for review. Acceptance by
  [the warning system][alert] is **UNVERIFIED**.
- **Model processes or planning choices beyond the demo.** [FARSITE][far]
  can model spot fires, [MTT][mtt] can compare fuel treatments, [Cell2Fire][c2]
  can use a separate spread-rate model, and [WRF-SFIRE][ana] couples fire and
  weather. These capabilities go beyond the [documented local model][model].
  A ranking of predictive accuracy on common Bulgarian incidents is
  **UNVERIFIED** against the [available Kresna evidence][test].

For the next comparison, freeze the inputs before seeing a second fire's perimeter,
publish the misses as well as overlap and score arrival only where independent
timestamps exist. This follows the [original predeclared test design][design] and
addresses the [uncertain dates in EFFIS][burn].

[issue]: https://linear.app/wildfirebg/issue/WIL-139/landscape-existing-wildfire-systems-and-where-wildfirebg-fills-a-gap
[snapshot]: https://github.com/velislav088/WildfireBG/tree/39f116687c1e7fe8978f83837d88d2b6ea47a6c1
[app]: ../README.md
[output]: model/spread-model.md#output
[fit]: model/validation.md#how-to-read-it
[test]: model/validation.md#result-in-one-sentence
[cal]: model/calibration.md
[limits]: model/spread-model.md#known-limitations
[report]: report/report.md#1-problem-and-users
[model]: model/spread-model.md
[data]: data/sources.md
[bench]: model/benchmarks.md#speed-cpu-versus-cuda
[tiles]: https://github.com/velislav088/WildfireBG/blob/39f116687c1e7fe8978f83837d88d2b6ea47a6c1/scripts/data/make_bulgaria_landscape.py#L108
[api]: api.md#get-v1landscapes
[plan]: plan.md#phases
[ems]: https://mapping.emergency.copernicus.eu/about/rapid-mapping-manual/product-overview/
[eg]: https://civil-protection-knowledge-network.europa.eu/news/summer-2024-wildfires-europe-mapping-impact-and-response
[es]: https://mapping.emergency.copernicus.eu/documents/108/Day2_02_JointSession_Fire_EFFISandRMsynergies.pdf
[eff]: https://forest-fire.emergency.copernicus.eu/
[net]: https://forest-fire.emergency.copernicus.eu/about-effis/effis-network
[danger]: https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/fire-danger-forecast
[active]: https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/active-fire-detection
[burn]: https://forest-fire.emergency.copernicus.eu/about-effis/technical-background/rapid-damage-assessment
[ops]: https://trafficnews.bg/bulgaria/mitov-pozharite-se-slediat-realno-vreme-chrez-satelitnata-353147/
[ais]: https://www.mvr.bg/upload/15593/8121з-1055-правила-за-аис-17-08-2021.pdf
[ag]: https://www.mvr.bg/en/пожарна-безопасност-и-защита-на-населението/информационно-аналитична-дейност
[alert]: https://www.mvr.bg/upload/8120/наредба_bg-alert.pdf
[reach]: https://www.mvr.bg/gdpbzn/info-center/пресцентър/новини/76153
[heat]: https://www.iag.bg/news/lang/1/id/17053/display
[range]: https://www.iag.bg/news/lang/1/id/12147/display
[relay]: https://shumen.iag.bg/news/lang/1/id/18068/display
[hs]: https://kardjali.iag.bg/data/news/19367/Zapoved_pojaroopasen_sezon-2026__1_.pdf
[met]: https://weather.bg/pojaroopasnostPlus/
[reg]: https://riosvbl.org/index.php/priroda/natura-2000
[dir]: https://www.moew.government.bg/bg/kontakti/regionalni-inspekcii-po-okolnata-sreda-i-vodite/
[office]: https://riosvbl.org/index.php/contacts?tmpl=component
[flam]: https://owfflammaphelp62.firenet.gov/What_s_New_in_FlamMap_v6.0.htm
[mtt]: https://owfflammaphelp62.firenet.gov/Runs/Minimum_Travel_Time_Tab.htm
[far]: https://owfflammaphelp62.firenet.gov/FARSITE/FARSITE_Model_Settings_Tab.htm
[c2]: https://github.com/cell2fire/Cell2Fire
[wrf]: https://wiki.openwfm.org/wiki/WRF-SFIRE
[bgtest]: https://annals-csis.org/Volume_8/pliks/459.pdf
[kres]: https://www.math.bas.bg/bgsiam/docs/bgsiam_2018_abstracts-v2.pdf
[ins]: https://www.ozk.bg/bg/zastrahovki-na-zemedelska-produktsiya-i-zhivotni/zemedelski-kulturi
[scope]: https://insait.ai/bg/firescope-ai-is-expanding-to-asia/
[firms]: https://firms.modaps.eosdis.nasa.gov/
[cell]: https://arxiv.org/pdf/1905.09317
[ana]: https://arxiv.org/pdf/1202.3209
[bul]: https://www.bulstrad.bg/produkti/selskostopanski-zastrahovki/zemedelski-kulturi
[ww16]: https://wwfeu.awsassets.panda.org/downloads/fire-survey-wwf_28-03-25.pdf#page=16
[ww27]: https://wwfeu.awsassets.panda.org/downloads/fire-survey-wwf_28-03-25.pdf#page=27
[ww32]: https://wwfeu.awsassets.panda.org/downloads/fire-survey-wwf_28-03-25.pdf#page=32
[ww33]: https://wwfeu.awsassets.panda.org/downloads/fire-survey-wwf_28-03-25.pdf#page=33
[ww35]: https://wwfeu.awsassets.panda.org/downloads/fire-survey-wwf_28-03-25.pdf#page=35
[ww36]: https://wwfeu.awsassets.panda.org/downloads/fire-survey-wwf_28-03-25.pdf#page=36
[ww56]: https://wwfeu.awsassets.panda.org/downloads/fire-survey-wwf_28-03-25.pdf#page=56
[ww58]: https://wwfeu.awsassets.panda.org/downloads/fire-survey-wwf_28-03-25.pdf#page=58
[ww61]: https://wwfeu.awsassets.panda.org/downloads/fire-survey-wwf_28-03-25.pdf#page=61
[basic]: https://owfflammaphelp62.firenet.gov/Runs/Fire_Behavior_Options_Tab.htm
[code]: https://github.com/openwfm/WRF-SFIRE
[design]: model/validation.md#part-1-plan-committed-before-the-runs
