# Журнал испытаний датчиков

Как найти приборы, которые прошли повторную проверку после отказа? В [report.sql](report.sql) окно lag берёт предыдущий результат по серийному номеру, а row_number оставляет последнюю попытку. История измерений сохраняется.

| Датчик | Точек | Вне допуска | Сбоев сигнала | Ранее | Сейчас |
|---|---:|---:|---:|---|---|
| PT-01 | 11 | 1 | 0 | — | FAIL |
| PT-07 | 3 | 0 | 0 | FAIL | PASS |
| PT-08 | 3 | 0 | 1 | — | FAIL |

PT-01 взят из [протокола проверки 4–20 мА](https://github.com/TommyLean/engineering-test-automation). Два остальных примера добавляет [demo.sql](demo.sql). Все данные учебные.

## Локальный запуск в PowerShell

Понадобятся Python 3.12 и Docker Compose. Следующие команды создают локальную базу на порту 55432. При повторном запуске с тем же томом используйте исходный пароль.

~~~powershell
$env:BENCH_PASSWORD = [guid]::NewGuid().ToString("N")
$env:DATABASE_URL = "postgresql://postgres:$($env:BENCH_PASSWORD)@127.0.0.1:55432/bench"
docker compose up -d --wait
python -m pip install -r requirements.txt
python journal.py init
python journal.py load --serial PT-01 --start 2026-03-01T10:00:00+03:00 --csv protocol.csv
Get-Content demo.sql | docker compose exec -T db psql -U postgres -d bench -v ON_ERROR_STOP=1
python journal.py report
python -m pytest -q
docker compose down
~~~

Для существующей пустой базы PostgreSQL достаточно задать DATABASE_URL. Тест подключения создаёт временную схему внутри транзакции и откатывает изменения. Если переменная отсутствует, pytest пропустит этот тест.

## Что хранится

Один прибор может пройти несколько испытаний. Уникальны пара «прибор и начало испытания» и время отсчёта внутри испытания. Повторный импорт с тем же временем отклоняется. Все строки одной попытки записываются в одной транзакции.

Из CSV берутся time_s, reference_bar, current_ma и tolerance_bar. Представление checked заново считает погрешность и статус по исходному току. Для арифметики используется numeric. Выход тока за пределы 3,6–21 мА учитывается отдельно и исключается из расчёта максимальной погрешности. Любой такой сбой блокирует положительный итог. Схема рассчитана на диапазон 0–10 бар.
