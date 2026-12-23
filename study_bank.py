"""Matched scenario pairs. The first answer is the key before server shuffling."""
ITEMS=[]
def pair(criterion,ua,en):
    a,b=ua.split('|'),en.split('|')
    assert len(a)==len(b)==10
    q=list(zip(a,b))
    ITEMS.append((criterion,q[0],q[1:5],q[5],q[6:]))

pair('cognitive',
'Знижка від 100 грн включно. Код total > 100. На якій сумі він помиляється?|100|99|101|0|Дозволено до 8 файлів включно. Код count < 8. Яку кількість він помилково відхилить?|8|7|9|1',
'Discount starts at 100 inclusive. Where does total > 100 fail?|100|99|101|0|Up to 8 files inclusive. Which count does count < 8 incorrectly reject?|8|7|9|1')
pair('cognitive',
'Користувач увійшов у систему. Що підтверджує право читати конкретну приватну нотатку?|Перевірка прав на нотатку сервером|Дійсний сеанс без перевірки власника|Фільтрація списку в браузері|Непередбачуваний номер нотатки|Учасник команди редагує лише власні чернетки. Де перевірити авторство?|У серверному обробнику запису|Лише при показі кнопки|При вході до команди|У локальному сховищі форми',
'A user signed in. What establishes access to a specific private note?|Server checks permissions for that note|Valid session without ownership check|Browser filters the list|Unpredictable note ID|Members may edit only their own drafts. Where should authorship be enforced?|Server write handler|Only when showing the button|At team sign-in|Local form storage')
pair('cognitive',
'Локально імпорт працює, у чистій CI бібліотеки немає. Що перевірити спочатку?|Список залежностей і крок встановлення|Версію редактора коду|Порядок тестів|Лише назву гілки|У контейнері бракує пакета, який є на ноутбуці. Що визначає його наявність в образі?|Кроки складання й перелік пакетів|Список пакетів хоста|Назва контейнера|Порядок запуску тестів',
'Import works locally but a clean CI job lacks the library. What to check first?|Dependency list and install step|Editor version|Test order|Only the branch name|A container lacks a package present on the laptop. What determines its inclusion in the image?|Build steps and dependency list|Host package list|Container name|Test order')
pair('activity',
'Потрібна пагінація без зміни формату відповіді. Яке завдання дати ШІ?|Додай limit, збережи JSON, перевір старий запит|Додай limit і обгорни список у новий об’єкт|Перепиши маршрут і онови всі клієнти|Додай limit, перевір лише швидкість|Функція падає на порожньому вводі. Контракт вимагає 0. Який запит найточніший?|Для порожнього вводу поверни 0, додай тест, збережи решту поведінки|Для всіх помилок повертай 0|Поверни null і онови тип|Заміни порожній список на список із нулем у тесті',
'Add pagination without changing response shape. Which prompt fits?|Add limit, preserve JSON, test old request|Add limit and wrap list in a new object|Rewrite route and update all clients|Add limit, test only speed|Empty input crashes. Contract requires 0. Best prompt?|Return 0 for empty input, add a test, preserve other behavior|Return 0 for all errors|Return null and update type|Replace empty test input with a list containing zero')
pair('activity',
'Для правила x ≥ 18 який набір перевіряє саму межу й обидві сусідні цілі точки?|17, 18, 19|16, 17, 19|18, 19, 20|0, 10, 18|Для ліміту x ≤ 50 які цілі значення перевірять межу та обидва найближчі боки?|49, 50, 51|48, 49, 51|49, 51, 52|0, 25, 50',
'For x ≥ 18, which set checks the boundary and both adjacent integers?|17, 18, 19|16, 17, 19|18, 19, 20|0, 10, 18|For x ≤ 50, which set checks the boundary and both nearest integers?|49, 50, 51|48, 49, 51|49, 51, 52|0, 25, 50')
pair('activity',
'ШІ виправив сортування й заодно змінив формат дати. Як ізолювати виправлення?|Відокремити зміну дат і перевірити сортування|Залишити обидві зміни разом після запуску|Перезаписати очікувані дати у тестах|Відкотити лише сортування|Після рефакторингу змінилися коди помилок API. Як зберегти контракт?|Відновити попередні коди й перевірити тестами|Оновити тести під нові коди|Перевірити тільки успішний запит|Прибрати перевірку коду з тестів',
'AI fixed sorting and changed date formatting. How to isolate the fix?|Separate date changes and test sorting|Keep both after a startup check|Overwrite expected dates in tests|Revert only sorting|Refactoring changed API error codes. How to preserve the contract?|Restore previous codes and test them|Update tests to new codes|Check only success|Remove status assertions')
pair('reflective',
'ШІ запропонував метод із нової версії. Як перевірити сумісність без оновлення?|Звірити встановлену версію з її документацією та прикладом|Переглянути лише останню документацію|Запустити приклад на новій версії|Покластися на автодоповнення іншого проєкту|Приклад із мережі містить невідомий параметр. Як перевірити підтримку?|Зіставити сигнатуру у своєму середовищі з документацією версії|Порахувати згадки в мережі|Запитати ту саму модель ще раз|Перевірити тільки синтаксис файлу',
'AI suggests a newer method. How to check compatibility without upgrading?|Check installed version against its docs and example|Use latest docs only|Run on newer version|Trust another project’s autocomplete|An online sample uses an unknown parameter. How to check support?|Compare local signature to versioned docs|Count online mentions|Ask the same model again|Check file syntax only')
pair('reflective',
'Тест перевіряє лише довжину відсортованого списку. Чого він не виявить?|Зворотного порядку за тієї самої довжини|Втрати одного елемента|Додавання одного елемента|Повернення порожнього списку замість трьох значень|Перевірено тільки HTTP 200. Що може залишитися непоміченим?|Неправильна сума в JSON при 200|Помилка HTTP 500|Відповідь HTTP 404|Відповідь HTTP 204',
'A sorting test only checks length. Which issue can it miss?|Reverse order with unchanged length|One missing element|One added element|Empty list instead of three values|Only HTTP 200 is checked. What can pass unnoticed?|Wrong JSON total with 200|HTTP 500|HTTP 404|HTTP 204')
pair('reflective',
'Дві версії функції дали однакову відповідь на одному наборі. Що доведено?|Збіг на цьому наборі|Еквівалентність для всіх значень|Однакова швидкість|Повна сумісність типів|Після зміни пройшли тести лише для додатних чисел. Який висновок допустимий?|Перевірені приклади пройдено|Усі додатні числа оброблено правильно|Нуль оброблено правильно|Для від’ємних чисел поведінка збережена',
'Two functions agree on one dataset. What is established?|Agreement on that dataset|Equivalence for all inputs|Identical speed|Complete type compatibility|Only tests for positive inputs passed. What follows?|The tested examples passed|All positive inputs work|Zero works|Behavior for negatives is unchanged')
