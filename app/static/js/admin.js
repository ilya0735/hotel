import { $, api, escape as esc, pretty, modal, toast, roleNames } from './ui.js';
import { options, choose, search, contains, listing, hotelFields, add, action } from './panel.js';

function activeBadge(item, yes, no) {
    return `<span class="badge ${item.is_active ? '' : 'cancelled'}">${item.is_active ? yes : no}</span>`;
}
const stateFilter = choose('state', 'Все статусы', { active: 'Активные', inactive: 'Неактивные' });
const stateMatch = (item, f) => !f.state || item.is_active === (f.state === 'active');

export async function users(root, me) {
    const items = await api('/admin/users');
    listing(root, {
        filters: search('ID или email') + choose('role', 'Все роли', roleNames) + stateFilter,
        headers: ['ID', 'Почта', 'Роль', 'Статус', 'Регистрация', 'Действия'],
        items,
        match: (u, f) => contains(f.q, u.id, u.email) && (!f.role || f.role === u.role) && stateMatch(u, f),
        row: u => [
            u.id,
            esc(u.email),
            roleNames[u.role],
            activeBadge(u, 'Активен', 'Заблокирован'),
            pretty(u.created_at),
            u.id === me.id
                ? '<small>Ваш аккаунт</small>'
                : action('role', u.id, 'Сменить роль') +
                  action('status', u.id, u.is_active ? 'Заблокировать' : 'Разблокировать'),
        ],
        onTask: (task, u, refresh) => {
            const role = task === 'role';
            const title = role
                ? 'Сменить роль'
                : u.is_active
                  ? 'Заблокировать пользователя?'
                  : 'Разблокировать пользователя?';
            modal(
                title,
                `<p>${esc(u.email)}</p>` +
                    (role
                        ? `<label>Роль<select name="role">${options(roleNames, u.role)}</select></label>`
                        : `<p>${u.is_active ? 'Пользователь потеряет доступ к аккаунту.' : 'Пользователь снова сможет войти.'}</p>`),
                role ? 'Сохранить' : u.is_active ? 'Заблокировать' : 'Разблокировать',
                async values => {
                    const data = role ? { role: values.role } : { is_active: !u.is_active };
                    Object.assign(u, await api('/admin/users/' + u.id + '/' + task, 'PATCH', data));
                    refresh();
                    toast('Аккаунт обновлён');
                },
                !role && u.is_active
            );
        },
    });
}

export async function hotels(root) {
    const items = await api('/admin/hotels');
    const render = listing(root, {
        filters:
            search('Отель, город, email или ID') +
            stateFilter +
            choose('manager', 'Все отели', { none: 'Без менеджера', assigned: 'С менеджером' }),
        controls: add('Добавить отель'),
        headers: ['ID', 'Отель', 'Город', 'Звёзды', 'Менеджер', 'Статус', 'Действия'],
        items,
        match: (h, f) =>
            contains(f.q, h.name, h.id, h.city, h.manager_email) &&
            stateMatch(h, f) &&
            (!f.manager || Boolean(h.manager_id) === (f.manager === 'assigned')),
        row: h => [
            h.id,
            esc(h.name),
            esc(h.city),
            h.stars + ' ★',
            esc(h.manager_email || 'Не назначен'),
            activeBadge(h, 'Активен', 'Отключён'),
            h.is_active
                ? `<a class="link" href="/manager?hotel=${h.id}">Управлять</a>` +
                  action('assign', h.id, h.manager_id ? 'Сменить менеджера' : 'Назначить менеджера') +
                  action('disable', h.id, 'Отключить')
                : action('restore', h.id, 'Восстановить'),
        ],
        onTask: async (task, h, refresh) => {
            const path = '/admin/hotels/' + h.id;
            if (task === 'assign') {
                const managers = (await api('/admin/users?role=manager')).filter(u => u.is_active);
                if (!root.isConnected || root.closest('[inert]')) return;
                if (!managers.length) {
                    modal(
                        'Нет активных менеджеров',
                        '<a class="link" href="?tab=users">Назначить роль пользователю</a>'
                    );
                    return;
                }
                const choices = Object.fromEntries(managers.map(u => [u.id, u.email]));
                modal(
                    'Назначить менеджера',
                    `<p>${esc(h.name)}</p><label>Менеджер
                    <select name="manager" required><option value="">Выберите менеджера</option>${options(choices, h.manager_id)}</select></label>`,
                    'Назначить',
                    async ({ manager }) => {
                        const hotel = await api(path + '/manager', 'PATCH', { manager_id: +manager });
                        Object.assign(h, hotel, { manager_email: choices[manager] });
                        refresh();
                        toast('Менеджер назначен');
                    }
                );
                return;
            }
            const disable = task === 'disable';
            modal(
                disable ? 'Отключить отель?' : 'Восстановить отель?',
                `<p>${esc(h.name)} · ${esc(h.city)}</p><p>${disable ? 'Отель исчезнет из поиска и кабинета менеджера.' : 'Отель снова станет активным.'}</p>`,
                disable ? 'Отключить' : 'Восстановить',
                async () => {
                    Object.assign(h, await api(path, disable ? 'DELETE' : 'PATCH'));
                    refresh();
                    toast(disable ? 'Отель отключён' : 'Отель восстановлен');
                },
                disable
            );
        },
    });
    $('#add', root).onclick = () =>
        modal('Новый отель', hotelFields(), 'Создать', async values => {
            const created = await api('/admin/hotels', 'POST', { ...values, stars: +values.stars });
            items.unshift(created);
            $('.tools', root).reset();
            render();
            toast('Отель создан');
        });
}
