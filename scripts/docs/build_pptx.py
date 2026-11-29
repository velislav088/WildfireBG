# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the Bulgarian slide deck (T-083) as an editable .pptx, 16:9.

The outline (docs/presentation/outline.md) and the Bulgarian documentation
(docs/report/bg/report.md) are the sources. Text stays editable in PowerPoint and Google Slides:
no text is drawn into pictures. Speaker notes are in Bulgarian. Anything that depends on work that
is not finished is marked [TODO] on the slide, so nobody reads a placeholder as a fact.

    python scripts/docs/build_pptx.py [--out dist-docs/presentation.pptx]
"""

import argparse
import json
import tempfile
from pathlib import Path

import pymupdf
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
FONT = "Arial"  # full Cyrillic in PowerPoint and Google Slides; no font to embed
# The tokens of web/src/tokens.css (sage neutrals, jade action, orange for fire only).
BG, INK, MUTED = RGBColor(0xFB, 0xFD, 0xFC), RGBColor(0x1A, 0x21, 0x1E), RGBColor(0x5F, 0x65, 0x63)
JADE, JADE_SOFT, EMBER = RGBColor(0x20, 0x83, 0x68), RGBColor(0xE6, 0xF6, 0xEE), RGBColor(0xCC, 0x4E, 0x00)
RULE = RGBColor(0xDA, 0xDF, 0xDD)
W, H = Inches(13.333), Inches(7.5)
MARGIN = Inches(0.7)


def project_name() -> str:
    return json.loads((ROOT / "docs/report/bg/project.json").read_text(encoding="utf-8"))["name"]


def render(svg: Path) -> Path:
    out = Path(tempfile.mkdtemp()) / (svg.stem + ".png")
    pymupdf.open(svg)[0].get_pixmap(dpi=200).save(out)
    return out


def text(slide, x, y, w, h, paragraphs, size=20, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, spacing=1.15):
    box = slide.shapes.add_textbox(x, y, w, h)
    frame = box.text_frame
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    for index, item in enumerate(paragraphs):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = align
        paragraph.line_spacing = spacing
        if index:
            paragraph.space_before = Pt(size * 0.5)
        runs = item if isinstance(item, list) else [(item, {})]
        for chunk, style in runs:
            run = paragraph.add_run()
            run.text = chunk
            run.font.name = FONT
            run.font.size = Pt(style.get("size", size))
            run.font.bold = style.get("bold", bold)
            run.font.color.rgb = style.get("color", color)
    return box


def new_slide(deck, title, number, notes, kicker=None):
    slide = deck.slides.add_slide(deck.slide_layouts[6])  # blank
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = BG
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), H)
    bar.fill.solid()
    bar.fill.fore_color.rgb = JADE
    bar.line.fill.background()
    if kicker:
        text(slide, MARGIN, Inches(0.42), Inches(9), Inches(0.3), [kicker.upper()], size=12, color=JADE, bold=True)
    text(slide, MARGIN, Inches(0.72), W - 2 * MARGIN, Inches(1.0), [title], size=32, bold=True)
    text(slide, W - MARGIN - Inches(1.5), H - Inches(0.5), Inches(1.5), Inches(0.3), [f"{number}"],
         size=12, color=MUTED, align=PP_ALIGN.RIGHT)
    text(slide, MARGIN, H - Inches(0.5), Inches(8), Inches(0.3), [project_name()], size=12, color=MUTED)
    slide.notes_slide.notes_text_frame.text = notes
    return slide


def bullets(slide, items, x=MARGIN, y=Inches(1.95), w=None, size=22):
    w = w or (W - 2 * MARGIN)
    return text(slide, x, y, w, H - y - Inches(0.7), items, size=size, spacing=1.2)


def callout(slide, x, y, w, h, big, small, color=JADE):
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    card.adjustments[0] = 0.06
    card.fill.solid()
    card.fill.fore_color.rgb = JADE_SOFT
    card.line.color.rgb = RULE
    text(slide, x + Inches(0.25), y + Inches(0.2), w - Inches(0.5), Inches(0.9), [big], size=34, bold=True, color=color)
    text(slide, x + Inches(0.25), y + Inches(1.15), w - Inches(0.5), h - Inches(1.3), [small], size=16, color=MUTED)


def picture(slide, path, x, y, w=None, h=None):
    return slide.shapes.add_picture(str(path), x, y, width=w, height=h)


def table(slide, x, y, w, rows, col_widths, size=16):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), x, y, w, Inches(0.5) * len(rows))
    grid = shape.table
    for c, cw in enumerate(col_widths):
        grid.columns[c].width = Emu(int(w * cw))
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            cell = grid.cell(r, c)
            cell.text = value
            para = cell.text_frame.paragraphs[0]
            para.runs[0].font.name = FONT
            para.runs[0].font.size = Pt(size)
            para.runs[0].font.bold = r == 0
            para.runs[0].font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if r == 0 else INK
            cell.fill.solid()
            cell.fill.fore_color.rgb = JADE if r == 0 else (BG if r % 2 else JADE_SOFT)
    return shape


def build(out: Path) -> None:
    name = project_name()
    deck = Presentation()
    deck.slide_width, deck.slide_height = W, H
    n = 0

    def slide(title, notes, kicker=None):
        nonlocal n
        n += 1
        return new_slide(deck, title, n, notes, kicker)

    # 1. Title
    s = slide(name, "Здравейте. Казвам се Велислав Дончев. Представям %s: браузърен инструмент, който показва къде "
                    "един горски пожар в България вероятно ще се разпространи при избрана начална точка и вятър. "
                    "Проектът е в категория „Разпределени приложения“. (0:20 · общо 0:20)" % name)
    text(s, MARGIN, Inches(2.2), Inches(11), Inches(1.6),
         ["Къде би се разпространил един горски пожар в България?"], size=40, bold=True, color=JADE)
    text(s, MARGIN, Inches(4.0), Inches(11), Inches(1.6),
         ["Вероятностна карта, изчислена паралелно на видеокарта от работници на няколко машини",
          "Велислав Дончев · ПМГ „Васил Друмев“, Велико Търново · Ръководител: Георги Игнатов"], size=20, color=MUTED)

    # 2. The problem
    s = slide("Къде отива пожарът? Решават вятърът и теренът",
              "Пожарите у нас минават през стръмен терен и смесени гори, храсти и треви, а вятърът може да ги "
              "обърне за часове. Един пример: пожарът в Кресненското дефиле през август 2017 г. изгаря около 2 175 "
              "хектара (по наша реконструкция от снимки на Sentinel-2; публикувано проучване дава 2 111 ха). "
              "Който се учи как се държи пожарът, рядко има инструмент, който показва къде и защо. Казвам го ясно: "
              "това НЕ е оперативна прогноза, а образователен модел. (0:40 · общо 1:00)", "Проблемът")
    callout(s, MARGIN, Inches(2.0), Inches(4.0), Inches(2.4), "≈ 2 175 ха",
            "изгоряла площ при пожара в Кресненското дефиле, 24–30 август 2017 г. (реконструкция от Sentinel-2)")
    bullets(s, ["Вятърът и наклонът променят посоката за часове.",
                "Смес от гора, храсти и трева – различна лекота на запалване.",
                "Липсва лесен начин да се види къде и защо отива пожарът.",
                [("Образователна помощ, не оперативна прогноза.", {"bold": True, "color": EMBER})]],
            x=Inches(5.2), y=Inches(2.0), w=Inches(7.4), size=22)

    # 3. What it does
    s = slide("Точка и вятър → карта на вероятността",
              "Потребителят щраква начална точка, задава скорост и посока на вятъра и дължина на симулацията. "
              "Резултатът оцветява всяка клетка според дела от симулираните пожари, в които тя е изгоряла: жълто е "
              "почти винаги, лилаво – рядко, без цвят – никога. Работи на български и английски, от клавиатура и "
              "на телефон. (0:30 · общо 1:30)", "Какво прави")
    picture(s, ROOT / "docs/report/bg/figures/overlay-map.png", Inches(6.9), Inches(1.85), h=Inches(4.8))
    bullets(s, ["1. Изберете начална точка на картата.", "2. Задайте вятър: скорост и посока.",
                "3. Прочетете картата на вероятността за изгаряне.",
                [("Кресненско дефиле, 500 симулации, вятър 6 м/с към 225°.", {"size": 16, "color": MUTED})]],
            w=Inches(5.3), size=22)

    # 4. Demo cue
    s = slide("На живо: Кресненско дефиле, вятър 6 м/с", "ДЕМО (2:00 · общо 3:30). Преди началото: стекът работи (demo.ps1 status), картата е отворена веднъж с интернет и е избрано Кресненско дефиле. 1) Щракнете начална точка в гората близо до средата на пунктирания правоъгълник (границата на терена), не до ръба; точните координати са в docs/demo.md. 2) Вятър 6 м/с към 225°, продължителност по подразбиране (400 стъпки), „Стартирай симулация“: около 5 секунди. 3) Покажете градиента и че източният ръб следва долината на Струма, където има малко гора. 4) „Разпространение във времето“: „Пусни“ – пожарът расте около 10 секунди; спрете около стъпка 120 (≈ 24 мин) и прочетете площта; върнете плъзгача в края. Кажете, че времето е приблизително и за Кресна е твърде кратко. 5) Ако остава време – вятър 12 м/с на изток и как формата се завърта. РЕЗЕРВЕН ПЛАН: без интернет картата няма подложка, но пожарът и плъзгачът работят – кажете го и продължете; снимките са в docs/demo/. Ако стекът не тръгне: demo.ps1 stop, после start (reset не е нужен: той изтрива локалната база).", "Демонстрация")
    callout(s, MARGIN, Inches(2.0), Inches(5.6), Inches(2.4), "1 · 2 · 3",
            "точка → вятър → карта; прочетете вероятността, не „къде ще е огънят“")
    bullets(s, ["Покажете: градиентът на вероятността.", "Покажете: долината на Струма.",
                "Ако има време: вятър 12 м/с на изток.",
                [("Резерв: локален стек и снимки в docs/demo/.", {"color": MUTED, "size": 18})]],
            x=Inches(6.8), y=Inches(2.0), w=Inches(5.9), size=22)

    # 5. The model
    s = slide("Моделът: всяка горяща клетка пали 8 съседа",
              "Картата е мрежа от клетки по 30 м. На всяка стъпка горяща клетка опитва да запали всеки незагорял "
              "съсед с вероятност p. p тръгва от горивото (тревата се пали по-лесно от гората), расте при вятър към "
              "съседа и нагоре по склона. Пример: трева, равно, без вятър – p = 0,135; при 6 м/с право към клетката "
              "– около 0,21. Една симулация е един възможен пожар, затова пускаме 500 и броим: клетка, изгоряла в "
              "350 от 500, има вероятност 0,70 – „при този модел“, не „в действителност“. Всяко случайно число "
              "зависи само от зърното и позицията, затова резултатът се повтаря точно. (1:00 · общо 4:30)", "Как работи")
    text(s, MARGIN, Inches(2.0), Inches(12), Inches(0.9),
         ["p = ограничи( основа[гориво] × влажност × exp(0,07·V·cos θ) × exp(1,5·tan s) )"], size=20, bold=True, color=JADE)
    bullets(s, ["Клетъчен автомат, клетки 30 м; гориво, вятър и наклон.",
                "500 независими симулации → за всяка клетка: в колко от тях е изгоряла.",
                "Вероятност при този модел – не в действителността.",
                "Повторим резултат: случайните числа зависят само от зърното и позицията."],
            y=Inches(3.2), size=22)

    # 6. Distributed system
    s = slide("Разпределена система: уеб, API, опашка и работници",
              "Уеб приложението вика REST API. API проверява заявката и я поставя в опашка в PostgreSQL. Работници "
              "на няколко машини вземат задачи със SELECT … FOR UPDATE SKIP LOCKED, така че две машини никога не "
              "вземат една задача; ако работник изчезне, срокът на заключването изтича и задачата се връща. "
              "Работникът стартира двигателя wildfire-sim (C++17, CUDA). Паралелни и асинхронни изчисления: "
              "симулациите на ансамбъла са независими и се смятат паралелно на видеокартата. (0:40 · общо 5:10)", "Разпределени изчисления")
    picture(s, render(ROOT / "docs/report/bg/figures/architecture-bg.svg"), MARGIN, Inches(1.9), w=Inches(7.6))
    bullets(s, ["REST API (FastAPI, OpenAPI).", "Асинхронна опашка в PostgreSQL.", "Работници на няколко машини.",
                "Паралелно на видеокарта (CUDA)."],
            x=Inches(8.6), y=Inches(2.0), w=Inches(4.1), size=20)

    # 7. Evidence
    s = slide("Видеокартата: същият резултат, 9,8–13,4× по-бързо",
              "Първо построихме двигател за процесор като еталон; видеокартата се съди спрямо него с допуск 0,01 във "
              "всяка клетка. В пет сценария със зърна 11, 22 и 33 максималната разлика е 0 във всички 15 изпълнения, "
              "и на втора видеокарта (GTX 1660). Тестът може да се провали: умишлена грешка от 5 % във вятъра дава "
              "разлики 0,16–0,23. Казваме: това доказва, че видеокартата смята същия модел – не че моделът е верен. "
              "Скорост: мрежа 512×512, 500 симулации, 400 стъпки – 9,8 до 13,4 пъти по-бързо от една нишка. В "
              "приложението потребителят чака 4,4 с вместо 8,5 с, защото опашката, мрежата и рисуването също "
              "отнемат време. Честно: многонишков процесорен двигател би стеснил разликата; не сме го правили. (1:00 · общо 6:10)",
              "Доказателства")
    callout(s, MARGIN, Inches(2.0), Inches(3.8), Inches(2.3), "15 / 15", "изпълнения със състояние „същото“: максимална разлика 0, на две видеокарти")
    callout(s, Inches(4.75), Inches(2.0), Inches(3.8), Inches(2.3), "9,8–13,4×", "по-бързо от една нишка на процесор (RTX 5050)")
    callout(s, Inches(8.8), Inches(2.0), Inches(3.8), Inches(2.3), "0,16–0,23", "разлика при умишлена грешка от 5 % – тестът може да се провали")
    text(s, MARGIN, Inches(4.7), Inches(11.9), Inches(1.5),
         ["Това доказва, че видеокартата смята същия модел. Не доказва, че моделът е верен."], size=22, bold=True)

    # 8. Kresna, told honestly
    s = slide("Кресна 2017: резултатът, какъвто е",
              "Възстановихме изгорялата площ от две снимки на Sentinel-2: 2 175,6 ха; публикувано проучване – 2 111 ха. "
              "После сравнихме картата си с нея в единайсет изпълнения с предварително записани настройки. Резултатът е "
              "слаб: от предполагаемата начална точка край Мечкул, при 6 м/с към 225°, индексът на Жакар е 0,00 при "
              "праг 0,5; най-добрият от единайсетте е 0,11. Не знаем истинската начална точка и вятъра, имаме един "
              "пожар и не сме променяли параметри, за да подобрим числото. Втори, отделен резултат: когато търсим "
              "началната точка, вятъра и дължината, след като сме видели площта, най-доброто, което намерихме, е "
              "0,23 – това е нагласяне, не проверка. НЕ казвайте „валидиран“ и НЕ цитирайте 0,11 или 0,23 като "
              "точност. (1:00 · общо 7:10)", "Проверка")
    table(s, MARGIN, Inches(2.0), Inches(11.9), [
        ["Какво", "Индекс на Жакар (праг 0,5)", "Забележка"],
        ["Предполагаема точка, 6 м/с към 225°", "0,00", "основно изпълнение, настройки записани предварително"],
        ["Най-доброто от 11 изпълнения", "0,11", "вятър към 90°"],
        ["Нагласено след като площта е известна", "0,23", "най-доброто в това търсене; не е проверка"],
    ], [0.38, 0.22, 0.40], size=16)
    text(s, MARGIN, Inches(4.5), Inches(11.9), Inches(1.7),
         ["Слабо съвпадение, не валидиране. Площта е от правилния порядък, но на грешно място. Не сме променяли "
          "параметрите на модела, за да подобрим числото."], size=22, bold=True, color=EMBER)

    # 9. Security and standards
    s = slide("Сигурност и стандарти",
              "API проверява всяка заявка срещу типизиран модел и отхвърля твърде голямо тяло, твърде голям ансамбъл "
              "или мрежа и повече изчисления на клиент от часовия лимит (429). Адресът на клиента зад посредник се "
              "взема само от доверени звена. Файловете се търсят по идентификатор, не по път; заявките към базата са "
              "параметризирани; двигателят работи в отделен процес с времеви лимит. Стандарти: REST с JSON и "
              "OpenAPI, растери GeoTIFF, данни Copernicus (CC BY 4.0). (0:30 · общо 7:40)", "Качество")
    bullets(s, ["Типизирани заявки; ограничения за тяло, ансамбъл, мрежа и час.",
                "Адрес на клиента само от доверен посредник.",
                "Файлове по идентификатор, не по път; параметризирани заявки.",
                "Двигател в отделен процес с времеви лимит.",
                "REST/JSON с OpenAPI, GeoTIFF, данни Copernicus (CC BY 4.0).",
                "Решения със записи (ADR), всяка промяна – проверки и преглед."], size=22)

    # 10. What is new
    s = slide("Какво е ново и различно",
              "Професионалните симулатори (FARSITE, FlamMap) са настолни и физически. Ние не се състезаваме с тях: "
              "показваме несигурността като карта на вероятността в браузъра, на български, с реален български "
              "терен. Новото е комбинацията: повторим паралелен модел, видеокарта, равна на еталона, опашка за "
              "работници на няколко машини и честно представяне на ограниченията. (0:30 · общо 8:10)", "Различното")
    bullets(s, ["Вероятност вместо една линия на огъня – несигурността е видима.",
                "В браузъра, на български и английски, за обучаеми и публика.",
                "Повторим резултат: същото зърно → същата карта, байт по байт.",
                "Видеокарта, равна на еталона, доказано с тест, който може да се провали.",
                "Честно за ограниченията – казани преди журито да попита."], size=22)

    # 11. Where used, what next
    s = slide("Къде се ползва и какво следва",
              "Използва се като образователна помощ за обучаеми и планиращи и за широката публика. Следва: честен "
              "тест със заснета начална точка и запис на вятъра, променящо се време, искри и корони, истинска карта "
              "на горивата и още български райони. (0:20 · общо 8:30)", "Развитие")
    bullets(s, ["Сега: образователна помощ и демонстрация на разпределени изчисления.",
                "Следва: честен тест – заснета начална точка и запис на вятъра.",
                "Следва: променящо се време, искри и коронни пожари.",
                "Следва: реална карта на горивата и още български райони."], size=22)

    # 12. Thanks
    s = slide("Благодаря. Въпроси?", "(0:10 · общо 8:40) Благодаря за вниманието. Готов съм за въпросите (около 5 минути). "
              "Резервните слайдове са след този: ограничения, какво е реално и какво опростено, настройки.")
    text(s, MARGIN, Inches(2.4), Inches(8), Inches(2.5),
         ["Код: github.com/velislav088/WildfireBG (GPL-3.0 или по-нов)", "Демонстрация: на живо при защитата"],
         size=24)

    # Backup
    s = slide("Резерва: какво моделът не прави",
              "Параметрите са предварителни, не са нагласени по истински пожари. Един постоянен вятър, без метеорологични "
              "данни. Стъпката е около 12 секунди – груба скала по един модел за трева, вярна до два пъти, за гори "
              "не е проверена. Без искри и коронен пожар. Картата на горивата идва от земно покритие през "
              "предположена таблица. Малки промени в параметрите могат да превърнат угасващ пожар в такъв, който "
              "запълва картата. Това са сценарии, не прогнози.", "Резерва")
    bullets(s, ["Предварителни параметри, не нагласени по истински пожари.", "Един постоянен вятър, без метеорологични данни.",
                "Стъпка ≈ 12 с – груба скала по модел за трева.", "Без искри и коронен пожар.",
                "Горивата – от земно покритие през предположена таблица.", "Сценарии, не прогнози."], size=22)
    s = slide("Резерва: какво е реално и какво опростено",
              "Реално: терен Copernicus DEM, земно покритие Copernicus 2019, изгоряла площ от Sentinel-2, повторимост, "
              "равенство видеокарта–процесор, измерена скорост. Опростено: клетъчен автомат с три фактора, предварителни "
              "параметри, пет класа гориво по предположена таблица, постоянен вятър и влажност, груба времева скала, "
              "вероятност = дял от симулации, не шанс в действителността.")
    table(s, MARGIN, Inches(2.0), Inches(11.9), [
        ["Реално", "Опростено"],
        ["Терен: Copernicus DEM, 30 м", "Модел: клетъчен автомат с три фактора"],
        ["Земно покритие: Copernicus 2019", "Параметри: предварителни"],
        ["Пожарът 2017: 2 175,6 ха от Sentinel-2", "Вятър и влажност: постоянни"],
        ["Повторимост и равенство процесор–GPU", "Време: груба скала, ≈ 12 с на стъпка"],
        ["Скорост: 9,8–13,4× (измерена)", "Вероятност: дял от симулации, не шанс в действителността"],
    ], [0.5, 0.5], size=16)

    out.parent.mkdir(parents=True, exist_ok=True)
    deck.save(out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=ROOT / "dist-docs/presentation.pptx")
    build(parser.parse_args().out)
    print(f"wrote {parser.parse_args().out}")
