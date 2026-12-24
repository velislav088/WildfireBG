# Attribution

WildfireBG uses the following data. Keep this list in step with `sources.md` and show
the attribution text in the app footer and in the report.

## Text for the app footer

> Elevation: produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and
> Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved.
> Land cover: Copernicus Global Land Service, Land Cover 100 m, collection 3, epoch 2019 (v3.0.1),
> Buchhorn et al., doi:10.5281/zenodo.3939050, CC BY 4.0.
> Weather data by Open-Meteo.com (CC BY 4.0), https://open-meteo.com

Update this text when a data source is added or removed.

## Copernicus DEM

The public instance (COP-DEM-GLO-30-F) is licensed under the Copernicus WorldDEM-30 "Full, Free &
Open" licence. It grants reproduction, distribution, communication to the public, and adaptation and
combination with other data, free of charge (Articles 4 and 5). Article 6 requires these notices:

- When distributing or communicating the data to the public: "© DLR e.V. 2010-2014 and © Airbus
  Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights
  reserved".
- Where the data have been adapted or modified, which applies to WildfireBG because the DEM is reprojected
  and resampled: "produced using Copernicus WorldDEM-30 © DLR e.V. 2010-2014 and © Airbus Defence and
  Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved".

Checked on 9 November 2026 against the licence document linked from the Copernicus Data Space
COP-DEM page (Copernicus Contributing Missions data access, COP-DEM licences, 2025-06 edition).

## Copernicus Land Cover

Copernicus Global Land Service Land Cover 100 m, collection 3, is published on Zenodo under
CC BY 4.0 (checked 9 November 2026). Attribution, as the dataset record gives it:

Buchhorn, M., Smets, B., Bertels, L., De Roo, B., Lesiv, M., Tsendbazar, N.-E., Herold, M. and
Fritz, S. (2020). Copernicus Global Land Service: Land Cover 100m: collection 3: epoch 2019: Globe
(Version V3.0.1). Zenodo. doi:10.5281/zenodo.3939050

## Open-Meteo

CC BY 4.0. Attribution required: "Weather data by Open-Meteo.com", with a link to Open-Meteo
(https://open-meteo.com/) and to the licence (https://creativecommons.org/licenses/by/4.0/); the
web app links the two separately next to the current-wind button (T-035). Free for
non-commercial use with a rate limit. Commercial use requires a paid plan, which this
project does not use.

## ERA5 wind (Kresna back-test v2)

The historical wind comes from ERA5 through Open-Meteo (notice above). ERA5 is under the Copernicus
licence, which asks for: "Contains modified Copernicus Climate Change Service information 2017". Neither
the European Commission nor ECMWF is responsible for any use of it.

## NASA FIRMS and CMR (Kresna back-test v2)

NASA Earth science data are open, with no restriction on use. Credit: active fire detections from NASA's
Fire Information for Resource Management System (FIRMS, https://earthdata.nasa.gov/firms), part of
NASA's Earth Science Data and Information System (ESDIS). Overpass times are from the granule metadata
of NASA's Common Metadata Repository.

## Literature cited

- Filippi, J.-B., Mallet, V. and Nader, B. (2014). Evaluation of forest fire models on a large
  observation database. *Natural Hazards and Earth System Sciences*, 14, 3077–3091.
  doi:10.5194/nhess-14-3077-2014 (scores used to set the thresholds of the Kresna back-test v2)
- Gikov, A. and Dimitrov, P. (2019). Mapping of burned area and assessment of burn
  severity of the 2017 wild fires in Kresna gorge. *Journal of the Bulgarian Geographical
  Society*, 40, 10–16. doi:10.3897/jbgs.2019.40.2
- Pais, C. et al. (2021). Cell2Fire: a cell-based forest fire growth model to support
  strategic landscape management planning. *Frontiers in Forests and Global Change*, 4.
  doi:10.3389/ffgc.2021.692706 (cited for the cell-based approach)
- Rothermel, R. C. (1972). *A mathematical model for predicting fire spread in wildland
  fuels.* USDA Forest Service Research Paper INT-115.
