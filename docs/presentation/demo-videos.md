# Demo videos: shot list (T-085)

Generated from [`demo-storyboard.json`](demo-storyboard.json) by `node scripts/docs/record_demo.mjs --shotlist`.
Do not edit by hand: change the storyboard and regenerate. Three versions are recorded from the same
script against the running local stack at 1920 × 1080, with Bulgarian captions burned into the picture
and written to an `.srt`. There is no voice. The times are the planned time on screen per shot.

The captions and the recorded videos show model 0.3-provisional. The live model is the one in
`config/spread_model.yaml`. The recorder stops while the two differ: record from a checkout that still runs
the older model, or first rewrite the captions and their `model_version` and update the recorder's actions:
`time` and `length` still look for labels and controls that the current app has moved or replaced.

The speed-up, the equal maps and the planned Kresna scores in the captions were measured on model 0.2-provisional, which gives the same results as 0.3-provisional.

| Shot | Kind | 3 min | 5 min | 10 min | Caption |
|------|------|------:|------:|-------:|---------|
| `card-open` | card | 0:08 | 0:06 | 0:08 | WildfireBG: браузърен инструмент, който показва къде един горски пожар в България вероятно ще се разпространи при избрана начална точка и вятър. |
| `home` | action | 0:10 | 0:12 | 0:14 | Начална страница: какво е WildfireBG. Това е образователен инструмент, не оперативна прогноза. |
| `home-scroll` | action |  |  | 0:30 | Три стъпки: изберете начална точка, задайте вятъра, прочетете вероятността. Жълто значи почти всички симулирани пожари, тъмнолилаво значи малко. |
| `home-gpu` | action |  | 0:14 | 0:24 | Един симулиран пожар е само един възможен изход, затова програмата изпълнява 500 едновременно. Видеокартата върши хиляди малки еднакви задачи успоредно. |
| `open-map` | action | 0:06 | 0:06 | 0:08 | Отваряме картата. |
| `choose-kresna` | action | 0:11 | 0:12 | 0:14 | Избираме терена: Кресненско дефиле, с истински данни за релефа и земното покритие. Пунктираният правоъгълник е границата на терена. |
| `ignition` | action | 0:10 | 0:12 | 0:14 | Щракваме върху картата, за да изберем начална точка на пожара: гора близо до средата на терена. |
| `wind` | action | 0:11 | 0:13 | 0:16 | Задаваме вятъра: 6 м/с, който духа към югозапад (225°). |
| `run` | action | 0:14 | 0:14 | 0:18 | Стартираме симулацията: 500 симулирани пожара, 400 стъпки. Изчислението отнема само няколко секунди. |
| `result` | action | 0:24 | 0:28 | 0:44 | Всяка клетка показва дела на симулираните пожари, които са я достигнали: жълто почти винаги, лилаво рядко, без цвят никога. Това е вероятност при този модел, не в действителност. |
| `summary` | action |  | 0:16 | 0:24 | Панелът показва терена, вятъра, броя на симулираните пожари и стъпките. Всяка симулация има номер и може да се повтори точно. |
| `time` | action | 0:30 | 0:30 | 0:40 | Разпространение във времето: плъзгачът показва как расте очакваната изгоряла площ. Времето е груба оценка, не прогноза. |
| `opacity` | action |  | 0:10 | 0:14 | Плътността на слоя се променя, за да се вижда подложката на картата. |
| `wind-east` | action | 0:30 | 0:32 | 0:44 | Сменяме вятъра на 12 м/с към изток и пускаме нова симулация: формата на петното се завърта по посоката на вятъра. |
| `length` | action |  |  | 0:32 | Продължителността е кратка (100 стъпки), стандартна (400) или дълга (1000). По-дългата симулация отнема повече време. |
| `command-menu` | action |  | 0:18 | 0:20 | Меню с команди (Ctrl+K): терен, вятър, продължителност и език се сменят от клавиатурата. |
| `language` | action |  | 0:12 | 0:20 | Интерфейсът е на български и на английски. |
| `theme` | action |  |  | 0:15 | Има светла и тъмна тема. |
| `error-outside` | action |  | 0:14 | 0:18 | Начална точка извън терена се отхвърля още преди изчислението, с ясно съобщение. |
| `synthetic` | action |  |  | 0:34 | Изкуствените хълмове са втори терен за проверки. Кресна използва истински данни на Copernicus. |
| `card-system` | card |  |  | 0:32 | Зад бутона: уеб приложението вика REST API, API поставя изчислението в опашка в PostgreSQL, а работници го вземат и пускат двигателя на процесор или на видеокарта. |
| `card-gpu` | card |  |  | 0:36 | Първо построихме двигател за процесор като еталон. Видеокартата дава същия резултат и на синтетични тестови терени е 9,8 до 13,4 пъти по-бърза. Това не значи, че моделът е верен. |
| `card-kresna` | card |  | 0:26 | 0:40 | Сравнихме картата с пожара от 2017 г. Съвпадението е слабо: индекс на Жакар 0,00 и най-добре 0,11 при праг 0,5. Това е слабо съвпадение, не валидиране. |
| `card-limits` | card | 0:18 | 0:20 | 0:30 | Параметрите са предварителни, вятърът е постоянен, няма искри и коронен пожар. Това са сценарии, не прогнози. |
| `card-close` | card | 0:08 | 0:08 | 0:10 | Кодът е отворен, под GPL-3.0 или по-нов. Благодаря за вниманието. |
| **Total** | | **3:00** | **5:03** | **9:59** | |

The run shots also wait for the real engine, so the recorded length can be a few seconds longer.
