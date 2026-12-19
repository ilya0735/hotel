import { $, api, empty, retry } from './ui.js';
import { admin, options, reservations, statistics } from './panel.js';

async function render(root, tab, hotel, user) {
    const base = admin ? '/admin' : '/management/hotels/' + hotel.id;
    if (tab === 'bookings') return reservations(root, base);
    if (admin) {
        if (tab === 'overview') return statistics(root, base);
        const panel = await import('./admin.js');
        return tab === 'users' ? panel.users(root, user) : panel.hotels(root);
    }
    const panel = await import('./manager.js');
    return panel[tab](root, base, hotel);
}

export async function start(user) {
    const workspace = $('#workspace');
    const nav = $('#tabs');
    const tabs = new Set([...nav.children].map(link => link.dataset.tab));
    const select = $('#managed');
    const hotels = admin ? [] : await api('/management/hotels');
    if (!admin) {
        if (!hotels.length) {
            nav.hidden = true;
            select.add(new Option('Нет доступных отелей', ''));
            select.setAttribute('aria-busy', 'false');
            workspace.setAttribute('aria-busy', 'false');
            workspace.innerHTML = empty('Вам пока не назначены активные отели.');
            return;
        }
        const requested = Number(new URLSearchParams(location.search).get('hotel'));
        select.innerHTML = options(
            Object.fromEntries(hotels.map(h => [h.id, h.name + ' · ' + h.city])),
            requested
        );
        select.disabled = false;
        select.setAttribute('aria-busy', 'false');
        select.onchange = () => {
            const url = new URL(location.href);
            url.searchParams.set('hotel', select.value);
            if (url.href !== location.href) {
                history.pushState(null, '', url);
                showTab();
            }
        };
    }

    // Короткое хранение готовых вкладок только для выбранного отеля.
    const panels = new Map();
    const reset = () => panels.clear();
    document.addEventListener('datachange', reset);
    document.addEventListener('visibilitychange', reset);
    select?.addEventListener('input', reset);

    function prepare(tab, hotel) {
        const cached = panels.get(tab);
        if (cached && cached.hotel === hotel && performance.now() < cached.expires) return cached.ready;
        const panel = document.createElement('div');
        const ready = render(panel, tab, hotel, user).then(() => {
            if ($('.error:not(:empty)', panel) && panels.get(tab)?.ready === ready) panels.delete(tab);
            return panel;
        });
        panels.set(tab, { hotel, ready, expires: performance.now() + 12000 });
        ready.catch(() => {
            if (panels.get(tab)?.ready === ready) panels.delete(tab);
        });
        return ready;
    }

    function warmUp(event) {
        const link = event.target.closest('a[data-tab]');
        if (!link || link.hasAttribute('aria-current')) return;
        prepare(
            link.dataset.tab,
            hotels.find(h => h.id === Number(select?.value))
        );
    }
    nav.addEventListener('pointerover', warmUp);
    nav.addEventListener('focusin', warmUp);

    let revision = 0;
    async function showTab() {
        const current = ++revision;
        $('#dialog[open]')?.close();
        const url = new URL(location.href);
        const key = url.searchParams.get('tab');
        const tab = tabs.has(key) ? key : 'overview';
        const id = Number(url.searchParams.get('hotel'));
        const hotel = hotels.find(h => h.id === id) || hotels[0];
        if (hotel) {
            if (select.value !== String(hotel.id)) select.value = String(hotel.id);
            if (hotel.id !== id) {
                url.searchParams.set('hotel', hotel.id);
                history.replaceState(null, '', url);
            }
        }
        for (const link of nav.children) {
            link.href = '?tab=' + link.dataset.tab + (hotel ? '&hotel=' + hotel.id : '');
        }

        let panel;
        workspace.setAttribute('aria-busy', 'true');
        workspace.inert = true;
        try {
            panel = await prepare(tab, hotel);
        } catch (error) {
            panel = document.createElement('div');
            panel.innerHTML = retry(error);
            $('a', panel).onclick = event => {
                event.preventDefault();
                showTab();
            };
        }
        if (current !== revision) return;
        // Меняем выделение и содержимое за один кадр.
        for (const link of nav.children) {
            if (link.dataset.tab === tab) link.setAttribute('aria-current', 'page');
            else link.removeAttribute('aria-current');
        }
        workspace.replaceChildren(panel);
        workspace.inert = false;
        workspace.setAttribute('aria-busy', 'false');
    }

    nav.addEventListener('tabchange', showTab);
    window.addEventListener('popstate', showTab);
    return showTab();
}
