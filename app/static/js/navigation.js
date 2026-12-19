import { $, $$, page, loginLink, retry } from './ui.js';

const sections = { '/': 'home', '/my-bookings': 'bookings', '/favorites': 'favorites' };

async function prepareImages(main) {
    const images = $$('img', main).slice(0, 6);
    await Promise.all(
        images.map(image => {
            image.loading = 'eager';
            return image.decode().catch(() => {});
        })
    );
}

export async function start(user) {
    const originals = new Map([[page, { title: document.title, main: $('main').cloneNode(true) }]]);
    for (const template of $$('template[data-section]')) {
        originals.set(template.dataset.section, { title: template.dataset.title + ' · Простор', template });
    }

    function copySection(original) {
        if (original.main) return original.main.cloneNode(true);
        const main = $('main').cloneNode(false);
        main.append(document.importNode(original.template.content, true));
        return main;
    }

    let current = page;
    let revision = 0;
    let home;
    async function show(url, push = false, initial = false) {
        const key = sections[url.pathname];
        const request = ++revision;
        const original = originals.get(key);
        if (!initial && key === current && !$('main .empty a[href=""]')) return;
        const main = initial ? $('main') : key === 'home' && home ? home : copySection(original);
        let initHome;
        try {
            if (key === 'bookings') {
                const { bookings } = await import('./bookings.js');
                await bookings(main, initial);
            } else {
                const { favorites, homeSearch } = await import('./hotels.js');
                if (key === 'favorites') await favorites(main);
                else if (!home) initHome = homeSearch;
            }
            if (!initial) await prepareImages(main);
        } catch (error) {
            main.innerHTML = retry(error);
        }
        if (request !== revision) return;
        if (push) history.pushState(null, '', url);
        if (!initial) {
            $('#dialog[open]')?.close();
            $('main').replaceWith(main);
            current = key;
            document.body.dataset.page = key;
            document.title = original.title;
            for (const link of $$('#navigation a')) {
                if (link.pathname === url.pathname) link.setAttribute('aria-current', 'page');
                else link.removeAttribute('aria-current');
            }
            if (!user) $('#account a').href = loginLink();
            if (push) window.scrollTo(0, 0);
        }
        if (initHome) {
            initHome();
            home = main;
        }
    }

    await show(new URL(location.href), false, true);
    document.addEventListener('click', event => {
        if (event.defaultPrevented || event.button !== 0) return;
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        const link = event.target.closest('a[href]');
        if (!link || link.target || link.hasAttribute('download') || !link.getAttribute('href')) return;
        const url = new URL(link.href);
        if (
            url.origin !== location.origin ||
            url.search ||
            url.hash ||
            !Object.hasOwn(sections, url.pathname)
        )
            return;
        if (sections[url.pathname] === 'bookings' && !user) return;
        event.preventDefault();
        $('#navigation').classList.remove('open');
        $('.mobile-menu').setAttribute('aria-expanded', 'false');
        $('#account details')?.removeAttribute('open');
        show(url, true);
    });
    window.addEventListener('popstate', () => show(new URL(location.href)));
}
