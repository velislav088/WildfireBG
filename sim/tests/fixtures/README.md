# Engine output fixtures

`arrival_time_mean_small.tif` is the CPU output of the repository config, `request_small.json`
(seed 42, 200 members, 400 steps, ignition row 32 / col 32, wind 6 m/s toward 225 degrees),
and the checksum-verified `landscape_small` landscape. It is 64 x 64 float32, EPSG:32635,
30 m pixels, with the original landscape georeferencing. Arrival is in simulation steps,
ignition is 0, and 354 never-burned cells contain -1. GDAL_NODATA tag 42113 is `-1`.
This is an educational model output, not calibrated elapsed time.

Reproduce from the repository root (use a new empty output directory):

```powershell
New-Item -ItemType Directory arrival-fixture-out
sim/build-arrival-after/wildfire-sim.exe run --config config/spread_model-0.3.yaml --request sim/tests/fixtures/request_small.json --landscape sim/tests/fixtures/landscape_small --out arrival-fixture-out
Copy-Item arrival-fixture-out/arrival_time_mean.tif sim/tests/fixtures/arrival_time_mean_small.tif
```

The arrival TIFF SHA256 is `079f5721815e4dc128310dad437dbf85403c9c4819e8503975debbec1c71e524`.
`FixtureLandscape.RunsEndToEndWithFixtureRequest` compares its bytes and checks the old
probability checksum independently. The output manifest lists
`["burn_probability.tif", "arrival_time_mean.tif"]` and retains schema_version 1.

Before modifying the engine, the unchanged MSVC Release binary at commit
`7ece3efbb9d972b700efd7e9b6c2b2bc70fe2a97` produced probability SHA256
`265682ee80e17653fa44da5f93b5e034fb1b847970c2a87adb04da96fb33ebf9`.
Input SHA256 values from that capture:

| Input | SHA256 |
|-------|--------|
| config/spread_model.yaml | 625a06345dc2cfe90e87d846243083bb421e565b722d5700466e36c17a6ba206 |
| request_small.json | 27ece781b31c9cbc13be78812e0cadebac9e9390fad74e6348711387f089e141 |
| landscape_small/manifest.json | 555038feb8dcbf5416fe9273ea03d829f60688bd4e3e52e4a206807c9f02580d |

The landscape manifest records its two raster checksums. The original CUDA probability
baseline is still pending a visible GPU. Build the old revision separately, then run:

```powershell
python sim/tests/compare_probability_baseline.py --old-engine <old-build>/wildfire-sim.exe --new-engine <new-build>/wildfire-sim.exe --device cuda
```

This utility compares old and new on the same device; CPU/CUDA tolerance tests are separate.
