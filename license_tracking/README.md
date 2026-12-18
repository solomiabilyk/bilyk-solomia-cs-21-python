# CASE FI-65 — License Tracking Core

Модуль обліку ліцензій для Farma Inc., реалізований за принципами **SOLID** та **Hexagonal Architecture (Ports & Adapters)**. Ядро ізольоване від БД, мережі, файлової системи та UI: бізнес-правила залежать лише від абстракцій, а конкретні реалізації підключаються як змінні адаптери.

## Структура проєкту

- `license_tracking.py` — доменна модель (`License`, `LicenseStatus`), валідатор (`LicenseValidator`), порти (`LicenseRepository`, `ReportExporter`, `Clock`), сервіс (`LicenseService`) та адаптери (`InMemoryLicenseRepository`, `CsvReportExporter`, `JsonReportExporter`, `FixedClock`).
- `test_license_tracking.py` — юніт-тести ядра без GUI, мережі та файлів (включно з перевіркою заміни адаптера експорту без зміни ядра).
- `README.md` — документація архітектури, антипатернів, SOLID та пріоритезованого техборгу[cite: 1, 2].

## Виявлені антипатерни та як їх усунуто

- **God Class / монолітний модуль** (валідація, зберігання, формування звітів і доменна логіка в одному класі) — розділено на `License`, `LicenseValidator`, `LicenseService`, порти та окремі адаптери[cite: 1, 2].
- **Жорстка зв'язаність із конкретними реалізаціями (порушення DIP)** — `LicenseService` отримує абстрактні порти через конструктор і не імпортує конкретні сховища чи експортери[cite: 1, 2].
- **Приховані залежності від оточення** (системний час, файли, мережа всередині ядра) — винесено у `Clock`, `ReportExporter` (повертає готовий рядок) та `LicenseRepository`[cite: 1, 2].
- **Мутабельний стан із побічними ефектами** — `License` оголошено як `@dataclass(frozen=True)`, а відкликання (`revoke_license`) створює оновлений екземпляр замість прихованої мутації[cite: 1, 2].

## Де застосовано принципи SOLID

- **SRP (Single Responsibility):** `License` оцінює статус на дату, `LicenseValidator` перевіряє правила реєстрації, `LicenseService` координує сценарії, а кожен адаптер відповідає за свій формат або сховище[cite: 1, 2].
- **OCP (Open/Closed):** нові формати звітів або сховища додаються новими адаптерами (наприклад, `JsonReportExporter` поруч із `CsvReportExporter`) без зміни `LicenseService`[cite: 1, 2].
- **LSP (Liskov Substitution):** будь-яка реалізація `LicenseRepository`, `ReportExporter` або `Clock` коректно підставляється в `LicenseService` без порушення контрактів[cite: 1, 2].
- **ISP (Interface Segregation):** порти розділені на вузькі інтерфейси (`LicenseRepository`, `ReportExporter`, `Clock`) замість єдиного «товстого» контракту[cite: 1, 2].
- **DIP (Dependency Inversion):** ядро залежить від абстракцій (`ABC`), а не від конкретних класів (`InMemoryLicenseRepository`, `CsvReportExporter`, `JsonReportExporter`, `FixedClock`)[cite: 1, 2].

## Заміна адаптерів без зміни ядра

Експортер або сховище перемикаються на рівні композиції (наприклад, передача `JsonReportExporter` замість `CsvReportExporter` у `LicenseService`), без редагування `License`, `LicenseValidator` чи `LicenseService`[cite: 1, 2].

## Тестування без GUI, мережі та файлів

```bash
python3 -m unittest discover -s . -p "test_license_tracking.py" -v