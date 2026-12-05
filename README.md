# Claude Skill: Sims 4 → GTA 5 clothing

Скиллы для Claude, которые переносят одежду из **The Sims 4** в **GTA 5** (freemode-пед `mp_f/mp_m_freemode_01`) через **Blender + Sollumz**: крой сохраняется, модель подгоняется под тело GTA, веса переносятся, результат экспортируется в **CodeWalker XML** (gen8 и gen9). Отдельный скилл помогает сделать дизайн принта на текстуру готовой модели.

*Claude skills that convert The Sims 4 clothing into GTA 5 freemode ped clothing via Blender + Sollumz: keeps the original fit, refits to the GTA body, transfers weights, exports CodeWalker XML. Includes a skill for designing prints on the garment texture.*

## Что внутри

| Скилл | Что делает |
|---|---|
| [`sims4-to-gta5-clothing`](sims4-to-gta5-clothing/SKILL.md) | Полный путь от FBX/.blend из Sims 4 до `.ydd.xml` + `.ytd.xml`: разбор меша, ретаргет по костям, подгонка без вздутий и проваливаний, веса, текстуры (в т.ч. нормаль Sims), экспорт Sollumz, проверка жёстким светом и в позе. |
| [`gta5-clothing-texture-design`](gta5-clothing-texture-design/SKILL.md) | Дизайн текстуры для готовой модели GTA 5: сначала концепты на согласование, затем нанесение графики проекцией на 3D-модель (без разрывов на швах UV) и сборка `.ytd`. |

## Что понадобится
- Исходник одежды из Sims 4 (FBX или .blend) и её текстуры.
- Тело GTA в XML (скелет `mp_f_freemode_01.yft.xml` и тела слотов).
- Сеть в среде Claude для установки Blender, Sollumz и pip-пакетов.
- CodeWalker, чтобы собрать из XML бинарные `.ydd` / `.ytd`.

## Установка
- **Claude (claude.ai / приложение):** заархивируйте папку нужного скилла (с `SKILL.md` внутри) в .zip и загрузите в настройках Claude, в раздел скиллов.
- **Claude Code:** скопируйте папки скиллов в `~/.claude/skills/` (или в `.claude/skills/` проекта).

## Темы
`claude` · `claude-skills` · `sims4` · `gta5` · `fivem` · `sollumz` · `blender` · `codewalker` · `modding`
