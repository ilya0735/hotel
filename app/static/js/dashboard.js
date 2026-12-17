import { $, api, params, empty } from './ui.js';
import { admin, hid, root, options, tab, tabs, reservations, statistics } from './panel.js';

export async function start(user) {
    let hotel,
        base = '/admin';
    if (!admin) {
        const hotels = await api('/management/hotels');
        if (!hotels.length) {
            root.innerHTML = empty('Вам пока не назначены активные отели.');
            return;
        }
        hotel = hotels.find(h => h.id === hid) || hotels[0];
        base = '/management/hotels/' + hotel.id;
        const select = $('#managed');
        select.innerHTML = options(
            Object.fromEntries(hotels.map(h => [h.id, h.name + ' · ' + h.city])),
            hotel.id
        );
        select.hidden = false;
        select.onchange = () => location.assign('?hotel=' + select.value + '&tab=' + tab);
        if (hotel.id !== hid) {
            params.set('hotel', hotel.id);
            history.replaceState(null, '', '?' + params);
        }
    }
    $('#tabs').innerHTML = Object.entries(tabs)
        .map(
            ([key, title]) =>
                `<a href="?tab=${key}${admin ? '' : '&hotel=' + hotel.id}" ${key === tab ? 'aria-current="page"' : ''}>${title}</a>`
        )
        .join('');
    if (tab === 'bookings') return reservations(base);
    if (admin) {
        if (tab === 'overview') return statistics(base);
        const panel = await import('./admin.js');
        return tab === 'users' ? panel.users(user) : panel.hotels();
    }
    const panel = await import('./manager.js');
    return panel[tab](base, hotel);
}
