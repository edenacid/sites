# Сборка прототипа в Figma по шаблону

Шаблон — секция «Пример базовых блоков» в Figma-файле проекта: две колонки — «Структура» (только
названия блоков) и «Состав блоков» (название + текст «Описание / Состав»). Внутри колонки — фрейм «ФП»,
в нём фреймы «Блок». Оформление копируем из шаблона, а не рисуем заново.

Перед работой загрузить скиллы figma-use и figma-generate-design, вызвать create_session. Шаблон
должен лежать в файле проекта: чужой шаблон не правим — просим пользователя скопировать его на страницу
проекта и прислать ссылку.

## 1. Найти шаблон

get_metadata по узлу секции шаблона → id колонок («Структура», «Состав блоков»), фрейма «ФП» и первого
«Блока» в каждой. Колонки и «ФП» должны быть с авторазметкой по высоте (Hug), иначе новые блоки уйдут за
край — тогда сначала включить её. В учебном шаблоне: Inter Bold 140 у названия, Inter 45 у текста,
«Описание» и «Состав» — Bold, межстрочный ~145%. Если в шаблоне другие шрифты — подставить их в fill().

## 2. Собрать секцию (один вызов use_figma)

Подставить id и массив блоков. Секция ставится на той же странице, справа от всего, что на ней есть.

```js
const page = await figma.getNodeByIdAsync("PAGE_ID");
await figma.setCurrentPageAsync(page);
const tpl = await figma.getNodeByIdAsync("TEMPLATE_SECTION_ID");
const sSrc = await figma.getNodeByIdAsync("STRUCTURE_COL_ID");
const cSrc = await figma.getNodeByIdAsync("COMPOSITION_COL_ID");
if (!tpl || !sSrc || !cSrc) return { error: "Не найден шаблон или колонка — проверь id" };

// загрузить все шрифты, которые уже стоят в колонках шаблона, + те, что ставит fill()
const fonts = new Set([JSON.stringify({family:"Inter",style:"Bold"}), JSON.stringify({family:"Inter",style:"Regular"})]);
for (const col of [sSrc, cSrc])
  for (const t of col.findAllWithCriteria({types:["TEXT"]}))
    for (const f of t.getRangeAllFontNames(0, t.characters.length)) fonts.add(JSON.stringify(f));
await Promise.all([...fonts].map(f => figma.loadFontAsync(JSON.parse(f))));

const blocks = [ ["Название блока", "Описание — 1–2 предложения", ["строка состава", "…"]] /* … */ ];

let maxX = 0;
for (const c of page.children) maxX = Math.max(maxX, c.x + c.width);
const section = figma.createSection();
section.name = "Функциональный прототип: <Страница>";
section.fills = [{type:"SOLID", color:{r:1,g:1,b:1}}];
section.x = maxX + 400; section.y = tpl.y;

function fill(body, b) {
  const h1 = "Описание\n", d = b[1] + "\n\n", h2 = "Состав\n", list = b[2].join("\n");
  body.characters = h1 + d + h2 + list;
  const L = body.characters.length;
  body.setRangeFontName(0, L, {family:"Inter",style:"Regular"});
  body.setRangeFontSize(0, L, 45);
  body.setRangeLineHeight(0, L, {unit:"PERCENT", value:145});
  body.setRangeFontName(0, h1.length, {family:"Inter",style:"Bold"});
  const s2 = h1.length + d.length;
  body.setRangeFontName(s2, s2 + h2.length, {family:"Inter",style:"Bold"});
}
function buildCol(src, x, withBody) {
  const col = src.clone();
  section.appendChild(col); col.x = x; col.y = 100;
  const fp = col.children.find(n => n.name === "ФП");
  const proto = fp.children[0];
  for (const ch of [...fp.children]) if (ch !== proto) ch.remove();
  const ids = [];
  for (let i = 0; i < blocks.length; i++) {
    const b = blocks[i];
    const blk = i === 0 ? proto : proto.clone();
    if (i > 0) fp.appendChild(blk);
    const t = blk.children.filter(n => n.type === "TEXT");
    t[0].characters = b[0]; t[0].name = b[0];
    if (withBody) { fill(t[1], b); t[1].name = "Описание и состав"; }
    ids.push(blk.id);
  }
  return { col, ids };
}
const s = buildCol(sSrc, 100, false);
const c = buildCol(cSrc, 2500, true);
section.resizeWithoutConstraints(4900, Math.max(s.col.height, c.col.height) + 200);
return { sectionId: section.id, structure: s.col.id, composition: c.col.id, blocks: c.ids };
```

Координаты колонок (100 и 2500) и ширина секции (4900) — как в учебном шаблоне; если шаблон другой,
взять из его метаданных.

## 3. Правки

Каждый вызов use_figma выполняется отдельно: в коде правки заново объявить fill() и загрузить шрифты
(тот же блок, что в разделе 2, но по колонкам новой секции). Дальше:
- найти блок в «ФП» по названию (первый текстовый узел блока);
- новый блок — клонировать соседний блок и вставить на нужное место (fp.insertChild(индекс, клон)) в
  обеих колонках;
- обновить название и вызвать fill();
- подогнать высоту секции, как в разделе 2.

После правок проверить скриптом, что в текстах не осталось лишнего (например, слов «очередь»,
«мобильн»), и вернуть порядок названий блоков в обеих колонках.

## 4. Проверка

- Один скриншот секции (get_screenshot) — текст не обрезан, блоки не наезжают.
- Для reviewer выгрузить тексты секции скриптом (названия и тексты всех блоков) в файл в scratchpad:
  у reviewer нет доступа к Figma.
- Файл прототипа и Figma должны совпадать: названия блоков, порядок, состав, кнопки и куда ведут.
