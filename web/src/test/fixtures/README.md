# Probability fixture

`burn_probability.tif` is synthetic test data (GPL-3.0-or-later), 16,758 bytes:
64x64, one float32 band, uncompressed, generated with rasterio. Row-major values:

```
p(row, col) = clamp(1 - hypot((col - 32) / 1.4, row - 32) / 20, 0, 1)
```

Top-left is zero, cell 32/32 is one, and outside the ellipse is transparent. This
formula is a fixture pattern and does not change or represent the simulation model.
Its WGS84 GeoTIFF tags use origin 25.5 E / 42.7 N, pixel sizes 0.000367/0.0002695
degrees. Placement tests use the API result's grid, as required by T-007.
