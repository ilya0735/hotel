import { $, $$, params, api, day, iso, pretty, guests, nights, escape, icon, modal, toast } from './ui.js';

const isDate = s =>
    /^\d{4}-\d\d-\d\d$/.test(s) && Number.isFinite(Date.parse(s)) && iso(new Date(s + 'T12:00')) === s;

export function initialStay() {
    let a = params.get('check_in'),
        b = params.get('check_out');
    if (!isDate(a) || a < day()) a = day(1);
    if (!isDate(b) || b <= a) {
        const end = new Date(a + 'T12:00');
        end.setDate(end.getDate() + 2);
        b = iso(end);
    }
    const n = Number(params.get('guests'));
    return { check_in: a, check_out: b, guests: Number.isInteger(n) && n >= 1 && n <= 100 ? n : 2 };
}

function calendar(form, close) {
    const popup = $('.dates .popup');
    const { check_in, check_out } = form.elements;
    let month, first, last;
    function label() {
        $('#period').textContent = pretty(check_in.value, false) + ' — ' + pretty(check_out.value, false);
    }
    label();
    function drawMonth(d) {
        const monthName = d
            .toLocaleDateString('ru-RU', { month: 'long', year: 'numeric' })
            .replace(' г.', '');
        const date = new Date(d);
        let html = `<div class="month"><b>${monthName}</b><div class="days">`;
        html += ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'].map(s => `<small>${s}</small>`).join('');
        html += '<span></span>'.repeat((date.getDay() + 6) % 7);
        while (date.getMonth() === d.getMonth()) {
            const value = iso(date);
            const state =
                value === first || value === last ? 'picked' : value > first && value < last ? 'between' : '';
            html += `<button type="button" class="${state}" data-date="${value}" aria-label="${pretty(value)}"
                ${value < day() ? 'disabled' : ''}>${date.getDate()}</button>`;
            date.setDate(date.getDate() + 1);
        }
        return html + '</div></div>';
    }
    const shift = n => new Date(month.getFullYear(), month.getMonth() + n, 1);
    function draw() {
        popup.innerHTML = `<div class="months">${drawMonth(month)}${drawMonth(shift(1))}</div>
            <button type="button" class="prev round" aria-label="Предыдущий месяц" ${iso(month) <= day() ? 'disabled' : ''}>${icon('chevron-left')}</button>
            <button type="button" class="next round" aria-label="Следующий месяц">${icon('chevron-right')}</button>
            <p class="muted" aria-live="polite">${last ? stayText() : 'Заезд ' + pretty(first) + ' · Выберите выезд'}</p>`;
        $('.prev', popup).onclick = () => {
            month = shift(-1);
            draw();
        };
        $('.next', popup).onclick = () => {
            month = shift(1);
            draw();
        };
        for (const button of $$('[data-date]', popup))
            button.onclick = () => {
                const value = button.dataset.date;
                if (last || value <= first) {
                    first = value;
                    last = '';
                    draw();
                } else {
                    check_in.value = first;
                    check_out.value = value;
                    label();
                    close();
                    $('.dates .trigger').focus();
                }
            };
    }
    function stayText() {
        return pretty(first) + ' — ' + pretty(last) + ' · ' + nights(first, last);
    }
    return () => {
        first = check_in.value;
        last = check_out.value;
        month = new Date(first.slice(0, 7) + '-01T12:00');
        draw();
    };
}

export function lookup(city, stay, hotelId) {
    const form = $('#lookup');
    const input = $('#city');
    const count = form.elements.guests;
    const list = $('#cities');
    const active = $('.location');
    input.value = city;
    for (const [k, v] of Object.entries(stay)) form.elements[k].value = v;
    let opened,
        cities = [],
        cursor = -1;
    function close() {
        if (!opened) return;
        if (opened.classList.contains('guests')) counter();
        $('.popup', opened).hidden = true;
        $('[aria-expanded]', opened).setAttribute('aria-expanded', 'false');
        opened = null;
        input.removeAttribute('aria-activedescendant');
        cursor = -1;
    }
    function show(picker) {
        close();
        opened = picker;
        $('.popup', picker).hidden = false;
        $('[aria-expanded]', picker).setAttribute('aria-expanded', 'true');
    }
    const draw = calendar(form, close);
    for (const trigger of $$('.trigger', form))
        trigger.onclick = () => {
            if (opened === trigger.parentElement) return close();
            show(trigger.parentElement);
            if (opened.classList.contains('dates')) draw();
            const popup = $('.popup', opened);
            if (popup.getBoundingClientRect().bottom > innerHeight)
                popup.scrollIntoView({ block: 'nearest' });
        };
    document.addEventListener('pointerdown', e => {
        if (opened && !opened.contains(e.target)) close();
    });
    form.onkeydown = e => {
        if (e.key === 'Escape') close();
    };
    function counter() {
        count.value = Math.max(1, Math.min(100, Math.trunc(Number(count.value) || 1)));
        $('#count').textContent = guests(+count.value);
        for (const b of $$('[data-step]'))
            b.disabled =
                +count.value + Number(b.dataset.step) < 1 || +count.value + Number(b.dataset.step) > 100;
    }
    counter();
    count.onchange = counter;
    for (const button of $$('[data-step]'))
        button.onclick = () => {
            count.value = Number(count.value) + Number(button.dataset.step);
            counter();
        };
    $('.done').onclick = () => {
        counter();
        close();
    };
    function suggestions(filter = '') {
        if (cityError) return;
        cursor = -1;
        input.removeAttribute('aria-activedescendant');
        const values = cities.filter(c => c.toLowerCase().includes(filter.trim().toLowerCase()));
        list.innerHTML =
            values
                .map(
                    (c, i) =>
                        `<button type="button" id="option${i}" role="option" data-city="${escape(c)}">${icon('map-pin')}${escape(c)}</button>`
                )
                .join('') || '<p>По этому запросу городов нет</p>';
        for (const item of $$('button', list))
            item.onclick = () => {
                input.value = item.dataset.city;
                close();
            };
    }
    let cityError = false;
    const loading = api('/hotels/cities')
        .then(values => {
            cities = values;
            if (opened === active) suggestions(input.value);
        })
        .catch(() => {
            cityError = true;
            list.innerHTML = '<p>Введите город вручную</p>';
        });
    input.onclick = () => {
        show(active);
        input.select();
        suggestions();
        if (list.getBoundingClientRect().bottom > innerHeight) list.scrollIntoView({ block: 'nearest' });
    };
    input.oninput = () => {
        show(active);
        suggestions(input.value);
    };
    input.onkeydown = e => {
        if (e.key === 'Enter' && cursor >= 0 && opened === active) {
            e.preventDefault();
            list.children[cursor].click();
        }
        if (!['ArrowDown', 'ArrowUp'].includes(e.key)) return;
        e.preventDefault();
        if (opened !== active) {
            show(active);
            suggestions(input.value);
        }
        const buttons = $$('button', list);
        if (!buttons.length) return;
        cursor =
            cursor < 0 && e.key === 'ArrowUp'
                ? buttons.length - 1
                : (cursor + (e.key === 'ArrowDown' ? 1 : -1) + buttons.length) % buttons.length;
        buttons.forEach((b, i) => b.setAttribute('aria-selected', cursor === i));
        input.setAttribute('aria-activedescendant', buttons[cursor].id);
        buttons[cursor].scrollIntoView({ block: 'nearest' });
    };
    function destination(target) {
        counter();
        const values = new URLSearchParams(new FormData(form));
        values.set('city', target);
        return (hotelId && target === city ? '/hotel/' + hotelId : '/search') + '?' + values;
    }
    form.onsubmit = async e => {
        e.preventDefault();
        let value = input.value.trim();
        if (!value) {
            input.focus();
            input.click();
            return;
        }
        await loading;
        value = cities.find(c => c.toLowerCase() === value.toLowerCase()) || value;
        location.assign(destination(value));
    };
    if ($('#all-cities')) {
        for (const place of $$('.place'))
            place.onclick = e => {
                e.preventDefault();
                location.assign(destination(place.dataset.city));
            };
        $('#all-cities').onclick = async () => {
            await loading;
            if (!cities.length) return toast('Не удалось получить города. Введите город в поиске.');
            const box = modal(
                'Все города',
                `<input type="search" aria-label="Поиск города" placeholder="Найти город">
                <div class="city-list">${cities.map(c => `<a href="${escape(destination(c))}">${escape(c)}</a>`).join('')}</div>
                <span hidden>Город не найден</span>`
            );
            $('input', box).oninput = e => {
                for (const a of $$('a', box))
                    a.hidden = !a.textContent.toLowerCase().includes(e.target.value.trim().toLowerCase());
                $('span', box).hidden = Boolean($('a:not([hidden])', box));
            };
        };
    }
}
