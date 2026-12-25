# Лабораторна робота № 3. Мультиагентна система на Google ADK 2.x

Варіант 10: **аудит доступності екрана за WCAG 2.2**.
Автор: Погорєлов М. І., група ПЗПІ-23-3.

П'ять LLM-агентів і п'ять функцій-вузлів у графі `Workflow` перевіряють HTML-код екрана:
три аудитори працюють паралельно, автор зводить звіт, код перевіряє номери критеріїв,
критик схвалює звіт або повертає його на доопрацювання (не більше 3 чернеток).

![Граф системи](docs/graph.png)

## Запуск

```bash
cd a11y-team
agents-cli install
cp .env.example .env      # вставити свій GEMINI_API_KEY
uv run pytest -q tests/unit                               # 25 тестів без API
uv run python run_cli.py eval/screens/s1_login.html       # команда агентів
uv run python run_cli.py eval/screens/s1_login.html --mode solo
agents-cli playground                                     # http://localhost:8080
```

## Експеримент

```bash
uv run python -m eval.run_experiment   # запуски, eval/results.csv
uv run python -m eval.blind            # сліпа ручна оцінка, eval/summary.md
uv run python -m eval.show_trace eval/results/S3_team.json
```

| Середнє на екран | Команда | Один агент |
|---|:---:|:---:|
| Знайдено відомих помилок | 5,0 з 6,2 | 3,8 з 6,2 |
| Якість 0–2 (сліпа оцінка) | 1,2 | 1,2 |
| Виклики моделі | 5,6 | 1,0 |
| Токени | 9967 | 1215 |
| Час, с | 11,1 | 3,7 |

## Документи

- [Паспорт системи](MAS-CARD.md)
- [Звіт](docs/Звіт_ЛР_3.docx)
- [Трасування](docs/traces)
