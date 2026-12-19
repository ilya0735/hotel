import { $, api, escape as esc, pretty, stars, money, day, icon, modal, toast, empty, submit } from './ui.js';
import {
    statistics,
    hotelFields,
    listing,
    add,
    action,
    search,
    contains,
    nameField,
    range,
    choose,
    options,
    table,
} from './panel.js';

export async function overview(root, base, h) {
    await statistics(
        root,
        base,
        `<div class="row heading">
        <div><h2>${esc(h.name)}</h2><p>${esc(h.city)} · ${stars(h.stars)}</p></div>
        <button id="edit" class="btn quiet">${icon('pencil')}Редактировать</button></div>`
    );
    $('#edit', root).onclick = () =>
        modal('Изменить отель', hotelFields(h), 'Сохранить', async values => {
            const updated = await api(base, 'PATCH', { ...values, stars: +values.stars });
            Object.assign(h, updated);
            $('#managed option[value="' + h.id + '"]').textContent = h.name + ' · ' + h.city;
            $('h2', root).textContent = h.name;
            $('.heading p', root).innerHTML = esc(h.city) + ' · ' + stars(h.stars);
            toast('Данные отеля обновлены');
        });
}

export async function categories(root, base) {
    const path = base + '/room-categories';
    const items = await api(path);
    function edit(item) {
        modal(
            item ? 'Изменить категорию' : 'Новая категория',
            nameField(item?.name) +
                `<label>Вместимость номера<input type="number" name="capacity" required min="1" max="100" value="${item?.capacity || 2}"></label>`,
            item ? 'Сохранить' : 'Создать',
            async values => {
                const data = { name: values.name, capacity: +values.capacity };
                if (item) Object.assign(item, await api(path + '/' + item.id, 'PATCH', data));
                else {
                    items.unshift(await api(path, 'POST', data));
                    $('.tools', root).reset();
                }
                refresh();
                toast(item ? 'Категория обновлена' : 'Категория создана');
            }
        );
    }
    const refresh = listing(root, {
        filters: search('Название категории'),
        controls: add('Добавить категорию'),
        headers: ['Категория', 'Вместимость', 'Действия'],
        items,
        match: (c, f) => contains(f.q, c.name),
        row: c => [
            esc(c.name),
            c.capacity,
            action('edit', c.id, 'Изменить') + action('delete', c.id, 'Удалить'),
        ],
        onTask: (task, c) => {
            if (task === 'edit') return edit(c);
            modal(
                'Удалить категорию?',
                `<p>${esc(c.name)}</p><p>Это действие нельзя отменить.</p>`,
                'Удалить',
                async () => {
                    await api(path + '/' + c.id, 'DELETE');
                    items.splice(items.indexOf(c), 1);
                    refresh();
                    toast('Категория удалена');
                },
                true
            );
        },
    });
    $('#add', root).onclick = () => edit();
}

function importFile(base, reload) {
    modal(
        'Импорт из Excel',
        `<p>На первом листе используйте четыре столбца в указанном порядке.</p>
        <ol><li>Категория</li><li>Дата</li><li>Выделено номеров</li><li>Цена за ночь</li></ol>
        <p>Укажите точное название категории из списка отеля. Дата в формате 2027-01-15. Укажите общее число номеров, включая уже забронированные.</p>
        <small>Данные для совпадающих категорий и дат обновятся. До 10 000 строк и 5 МБ.</small>
        <a class="link" href="/static/availability.xlsx" download>${icon('download')}Скачать шаблон</a>
        <label>Файл Excel<input type="file" accept=".xlsx" name="file" required></label>`,
        'Загрузить',
        async ({ file }, form) => {
            if (!/\.xlsx$/i.test(file.name) || file.size > 5 * 1024 * 1024)
                throw new Error('Выберите файл .xlsx до 5 МБ');
            const result = await api(base + '/availability/import', 'POST', new FormData(form));
            await reload();
            toast('Обработано строк — ' + result.processed);
        }
    );
}
export async function availability(root, base, hotel) {
    const categories = await api(base + '/room-categories');
    if (!categories.length) {
        root.innerHTML = empty(
            'Сначала создайте категории номеров.',
            `<a class="btn" href="?tab=categories&hotel=${hotel.id}">К категориям</a>`
        );
        return;
    }
    const names = Object.fromEntries(categories.map(c => [c.id, c.name]));
    root.innerHTML = `<div class="row heading"><h2>Номерной фонд</h2><div class="row actions">
        <button class="btn quiet" id="remove">Удалить записи</button>
        <button class="btn" id="import">${icon('upload')}Импорт Excel</button></div></div>
        <form id="inventory">
          <div class="tools">${range(day(), day(13))}${choose('category', 'Все категории', names)}
          ${choose('availability', 'Все номера', { free: 'Есть места', sold: 'Нет мест', last: 'Последний номер', none: 'Нет броней' })}
          <button class="btn dark">Показать</button></div>
          <div class="error" role="alert"></div>
        </form><div id="rows"></div>`;
    const form = $('#inventory', root);
    const results = $('#rows', root);
    let revision = 0;
    async function load(request) {
        const { from, to, category, availability } = Object.fromEntries(new FormData(form));
        if (!from || !to || from > to) throw new Error('Проверьте начало и конец периода');
        const query = new URLSearchParams({ date_from: from, date_to: to });
        if (category) query.set('category_id', category);
        const data = await api(base + '/availability?' + query);
        if (request !== revision) return;
        const rows = data.filter(
            a =>
                !availability ||
                {
                    free: a.quota > 0,
                    sold: a.quota === 0,
                    last: a.quota === 1,
                    none: a.booked_rooms === 0,
                }[availability]
        );
        table(
            results,
            ['Дата', 'Категория', 'Выделено', 'Забронировано', 'Свободно', 'За ночь'],
            rows.map(a => [
                pretty(a.stay_date),
                esc(a.category_name),
                a.total_rooms,
                a.booked_rooms,
                `<span class="badge ${a.quota ? '' : 'cancelled'}">${a.quota}</span>`,
                money(a.price_per_night),
            ])
        );
    }
    async function reload() {
        const request = ++revision;
        $('.error', form).textContent = '';
        results.setAttribute('aria-busy', 'true');
        try {
            await load(request);
            if (request === revision) $('button', form).textContent = 'Показать';
        } catch (e) {
            if (request === revision) $('.error', form).textContent = e.message;
        } finally {
            if (request === revision) results.setAttribute('aria-busy', 'false');
        }
    }
    submit(form, reload);
    form.oninput = () => {
        revision++;
        results.setAttribute('aria-busy', 'false');
        $('button', form).textContent = 'Применить';
    };
    $('#import', root).onclick = () => importFile(base, reload);
    $('#remove', root).onclick = () => {
        const { category, from, to } = Object.fromEntries(new FormData(form));
        modal(
            'Удалить записи?',
            `<p>Будут удалены цены и квоты выбранной категории за указанные даты включительно.</p>
            <label>Категория<select name="category" required><option value="">Выберите категорию</option>${options(names, category)}</select></label>
            <div class="pair">${range(from || day(), to || day())}</div>`,
            'Удалить записи',
            async values => {
                if (values.from > values.to) throw new Error('Проверьте даты');
                const query = new URLSearchParams({ date_from: values.from, date_to: values.to });
                const res = await api(
                    base + '/room-categories/' + values.category + '/availability?' + query,
                    'DELETE'
                );
                await reload();
                toast('Удалено записей — ' + res.processed);
            },
            true
        );
    };
    await reload();
}
