import {
    $,
    $$,
    api,
    page,
    params,
    empty,
    escape as esc,
    icon,
    toast,
    money,
    guests,
    nights,
    plural,
    stars,
    photo,
    modal,
    stay,
    loginLink,
    retry,
} from './ui.js';
import { initialStay, lookup } from './lookup.js';

const dates = initialStay();
const favoriteKey = 'prostor.favorites';
const note = '<p class="muted note">Фотографии интерьеров приведены для примера.</p>';
const home = '<a class="btn" href="/">Найти отель</a>';
const saved = new Set();
try {
    for (const id of JSON.parse(localStorage.getItem(favoriteKey) || '[]'))
        if (Number.isSafeInteger(id) && id > 0) saved.add(id);
} catch {
    /* Избранное может быть отключено в браузере. */
}

function heart(id) {
    return `<button class="round favorite" data-save="${id}" aria-pressed="${saved.has(id)}"
        aria-label="${saved.has(id) ? 'Убрать из избранного' : 'В избранное'}">${icon('heart')}</button>`;
}
function toggle(button) {
    const id = Number(button.dataset.save);
    const had = saved.has(id);
    had ? saved.delete(id) : saved.add(id);
    try {
        localStorage.setItem(favoriteKey, JSON.stringify([...saved]));
    } catch {
        had ? saved.add(id) : saved.delete(id);
        return toast('Браузер не разрешил сохранить избранное');
    }
    toast(had ? 'Отель удалён из избранного' : 'Отель добавлен в избранное');
    if (button.closest('#favorites')) {
        button.closest('article').remove();
        if (!saved.size) $('#favorites').innerHTML = empty('Вы пока не добавили отели', home);
    } else button.outerHTML = heart(id);
}
function card(h, query) {
    const url = '/hotel/' + h.id + '?' + esc(query.toString());
    return `<article class="card hotel-card">
      <div class="picture"><a href="${url}" aria-label="${esc(h.name)}"><img src="${photo(h.id)}" loading="lazy" alt=""></a>${heart(h.id)}</div>
      <div class="description">
        ${stars(h.stars)}<h3><a href="${url}">${esc(h.name)}</a></h3>
        <span class="muted">${icon('map-pin')} ${esc(h.city)}</span>
      </div>
      <div class="price">
        ${
            h.price_from !== undefined
                ? `<small>${guests(dates.guests)} · ${nights(dates.check_in, dates.check_out)}</small>
        <b>от ${money(h.price_from)}</b><small>от ${money(h.avg_price_per_night)} за ночь</small>`
                : ''
        }
        <a class="btn" href="${url}">Выбрать номер ${icon('arrow-right')}</a>
      </div></article>`;
}
export async function favorites(main) {
    const root = $('#favorites', main);
    const items = await Promise.all(
        [...saved].reverse().map(async id => {
            try {
                return card(await api('/hotels/' + id), new URLSearchParams(dates));
            } catch (error) {
                return `<article class="card unavailable">${heart(id)}Отель №${id} · ${esc(error.message)}</article>`;
            }
        })
    );
    root.innerHTML = items.join('') || empty('Вы пока не добавили отели', home);
    bindFavorites(root);
    if (items.length) root.insertAdjacentHTML('afterend', note);
}

async function results(city) {
    const root = $('#results');
    if (!city) {
        root.innerHTML = empty('Выберите город для поиска');
        return;
    }
    const query = new URLSearchParams({ city, ...dates });
    const items = await api('/hotels?' + query);
    document.title = city + ' · Отели · Простор';
    root.innerHTML = `<div class="heading row"><h1>${esc(city)}</h1><span class="muted" id="total"></span></div>`;
    if (!items.length) {
        root.insertAdjacentHTML(
            'beforeend',
            empty('Нет свободных номеров. Попробуйте другие даты или измените число гостей.')
        );
        return;
    }
    root.insertAdjacentHTML(
        'beforeend',
        `<div class="catalog">
      <button class="btn quiet filter-toggle" type="button" aria-expanded="false" aria-controls="filters">${icon('sliders-horizontal')} Фильтры и сортировка <span id="counter"></span></button>
      <form class="card stack filters" id="filters">
        <div class="heading row"><h3>Фильтры</h3><button type="reset" class="link">Сбросить</button></div>
        <label>Название отеля<input type="search" name="q" placeholder="Поиск по названию"></label>
        <fieldset><legend>Количество звёзд</legend>
          <div class="star-pick">${[1, 2, 3, 4, 5].map(s => `<label><input name="stars" type="checkbox" value="${s}"><span>${s} ★</span></label>`).join('')}</div>
        </fieldset>
        <fieldset><legend>Цена, ₽</legend>
          <select aria-label="Период цены" name="basis"><option value="price_from">За весь период</option><option value="avg_price_per_night">В среднем за ночь</option></select>
          <div class="pair"><input type="number" step="any" min="0" aria-label="Минимум" placeholder="От" name="min"><input type="number" step="any" min="0" aria-label="Максимум" placeholder="До" name="max"></div>
        </fieldset>
        <label>Сортировка<select name="order">
          <option value="low">Сначала дешевле</option><option value="high">Сначала дороже</option>
          <option value="stars">Больше звёзд</option><option value="name">По названию</option>
        </select></label>
      </form><div><div class="stack" id="matches"></div>${note}</div></div>`
    );
    const filters = $('.filters');
    const toggle = $('.filter-toggle');
    toggle.onclick = () =>
        toggle.setAttribute('aria-expanded', toggle.getAttribute('aria-expanded') !== 'true');
    for (const el of filters.elements) {
        if (!el.name || !params.has(el.name)) continue;
        if (el.tagName === 'SELECT' && ![...el.options].some(o => o.value === params.get(el.name))) continue;
        if (el.type === 'checkbox') el.checked = params.getAll(el.name).includes(el.value);
        else el.value = params.get(el.name);
    }
    function render() {
        const data = new FormData(filters);
        const { basis, q, min, max, order } = Object.fromEntries(data);
        const stars = data.getAll('stars').map(Number);
        const sorted = items
            .filter(
                h =>
                    (!stars.length || stars.includes(h.stars)) &&
                    h.name.toLowerCase().includes(q.trim().toLowerCase()) &&
                    (!min || +h[basis] >= +min) &&
                    (!max || +h[basis] <= +max)
            )
            .sort(
                (a, b) =>
                    ({
                        name: a.name.localeCompare(b.name, 'ru'),
                        stars: b.stars - a.stars,
                        low: a.price_from - b.price_from,
                        high: b.price_from - a.price_from,
                    })[order]
            );
        const count = [stars.length, q.trim(), min || max, order !== 'low'].filter(Boolean).length;
        $('#counter').textContent = count ? '· ' + count : '';
        const values = new URLSearchParams(query);
        for (const [k, v] of data) if (v) values.append(k, v);
        history.replaceState(null, '', '?' + values);
        $('#total').textContent = plural(sorted.length, ['отель', 'отеля', 'отелей']);
        $('#matches').innerHTML =
            sorted.map(h => card(h, values)).join('') ||
            empty(
                max && +min > +max ? 'Минимальная цена выше максимальной' : 'Нет отелей с такими параметрами',
                '<button class="btn quiet" id="clear">Сбросить фильтры</button>'
            );
        if ($('#clear')) $('#clear').onclick = () => filters.reset();
    }
    filters.oninput = render;
    filters.onreset = () => setTimeout(render);
    filters.onsubmit = e => {
        e.preventDefault();
        toggle.setAttribute('aria-expanded', 'false');
    };
    render();
}

async function hotel(user) {
    const id = $('#hotel').dataset.id;
    let h;
    try {
        h = await api('/hotels/' + id);
    } catch (error) {
        if (error.status !== 404) throw error;
        $('main').innerHTML = empty('Отель не найден или больше не принимает бронирования.', home);
        return;
    }
    document.title = h.name + ' · Простор';
    lookup(h.city, dates, id);
    const back = new URLSearchParams(params);
    back.delete('room');
    for (const [key, value] of Object.entries({ city: h.city, ...dates })) back.set(key, value);
    $('#back').href = '/search?' + back;
    $('#hotel').innerHTML = `<div class="row heading"><div>${stars(h.stars)}<h1>${esc(h.name)}</h1>
        <span class="muted">${icon('map-pin')} ${esc(h.city)}</span></div>${heart(h.id)}</div>`;
    const root = $('#rooms');
    const endpoint = '/hotels/' + id + '/room-categories?' + new URLSearchParams(dates);
    function book(room) {
        if (!user) {
            const url = new URL(location.href);
            for (const [key, value] of Object.entries(dates)) url.searchParams.set(key, value);
            url.searchParams.set('room', room.id);
            history.replaceState(null, '', url);
            return location.assign(loginLink());
        }
        modal(
            'Бронирование',
            `<h3>${esc(h.name)}</h3><p>${esc(room.name)} · ${guests(dates.guests)}</p>
           <p>${stay(dates)}</p><div class="summary row"><span>Итого</span><strong>${money(room.total_price)}</strong></div>
           <small>Отменить бронь можно до дня заезда.</small>`,
            'Подтвердить бронь',
            async () => {
                const current = (await api(endpoint)).find(r => r.id === room.id);
                if (!current || +current.total_price !== +room.total_price) {
                    await load();
                    throw new Error('Цена или наличие изменились. Закройте окно и выберите номер заново.');
                }
                try {
                    const b = await api('/bookings', 'POST', { category_id: room.id, ...dates });
                    location.assign('/my-bookings?created=' + b.id);
                } catch (error) {
                    if (error.status === 409) await load();
                    throw error;
                }
            }
        );
    }
    async function load() {
        const rooms = await api(endpoint);
        root.innerHTML = `<div class="heading row"><h2>Свободные номера</h2><span class="muted">${stay(dates)}</span></div>
         <div class="grid">${
             rooms
                 .map(
                     r => `<article class="card room">
            <img src="${photo(r.id)}" alt="">
            <div class="stack"><h3>${esc(r.name)}</h3>
            <span>${icon('users-round')} Мест в номере — ${r.capacity}</span><small>Свободно номеров — ${r.available_rooms}</small>
            <div class="summary"><b>${money(r.total_price)}</b><small>${money(r.avg_price_per_night)} за ночь</small></div>
            <button class="btn" data-room="${r.id}">Забронировать</button></div></article>`
                 )
                 .join('') || empty('Номеров на эти даты нет. Измените даты или число гостей в поиске.')
         }</div>${rooms.length ? note : ''}`;
        for (const b of $$('[data-room]')) b.onclick = () => book(rooms.find(r => r.id === +b.dataset.room));
        return rooms;
    }
    const rooms = await load();
    if (params.has('room') && user) {
        const room = rooms.find(r => r.id === +params.get('room'));
        history.replaceState(null, '', '?' + back);
        if (room) book(room);
        else toast('Этот номер уже недоступен');
    }
}
function bindFavorites(root) {
    root.addEventListener('click', e => {
        const button = e.target.closest('[data-save]');
        if (button) toggle(button);
    });
}

export async function start(user) {
    bindFavorites($('main'));
    if (page === 'hotel') return hotel(user);
    const city = params.get('city')?.trim() || '';
    lookup(city, dates);
    if (page === 'search') {
        try {
            await results(city);
        } catch (error) {
            $('#results').innerHTML = retry(error);
        }
        return;
    }
}

export function homeSearch() {
    lookup(params.get('city')?.trim() || '', dates);
    const images = [
        $('#scene'),
        ...['forest', 'snow'].map(name => {
            const image = new Image();
            image.fetchPriority = 'low';
            image.alt = '';
            image.src = '/static/images/' + name + '.jpg';
            return image;
        }),
    ];
    let index = 0;
    $$('.scene-controls button').forEach(
        (button, i) =>
            (button.onclick = async () => {
                index = (index + (i ? 1 : -1) + images.length) % images.length;
                const next = images[index];
                try {
                    await next.decode();
                } catch {
                    return toast('Не удалось загрузить фотографию');
                }
                if (images[index] !== next || next.isConnected) return;
                const current = $('#scene');
                if (!current) return;
                next.id = 'scene';
                current.replaceWith(next);
            })
    );
}
