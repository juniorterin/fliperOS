'use client';

import { ArrowUpRight, Search } from 'lucide-react';
import { useMemo, useState } from 'react';
import { useI18n } from '@/i18n/I18nProvider';
import data from '@/lib/references.json';

// A página de referências: tudo de que o FliperOS é feito, por grupo, com o
// link e o que ele faz aqui. A lista é src/lib/references.json, a mesma da
// página References da wiki (scripts/references-wiki.mjs).
type Item = { name: string; url: string; en: string; pt: string };
type Group = { id: string; title: { en: string; pt: string }; items: Item[] };
const GROUPS = data.groups as Group[];

function host(url: string) {
  const u = new URL(url);
  return (u.hostname.replace(/^www\./, '') + u.pathname).replace(/\/$/, '');
}

export function References() {
  const { t, locale } = useI18n();
  const lang = locale.startsWith('pt') ? 'pt' : 'en';
  const [query, setQuery] = useState('');
  const groups = useMemo(() => {
    const q = query.trim().toLowerCase();
    return GROUPS.map((g) => ({
      ...g,
      items: q ? g.items.filter((i) => `${i.name} ${i[lang]} ${i.url}`.toLowerCase().includes(q)) : g.items,
    })).filter((g) => g.items.length);
  }, [query, lang]);
  const total = groups.reduce((n, g) => n + g.items.length, 0);
  return (
    <section aria-label={t.nav.pages.references} className="relative pb-20 sm:pb-28">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <label className="relative block w-full sm:max-w-sm">
            <span className="sr-only">{t.references.search}</span>
            <Search className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-comment" aria-hidden="true" />
            <input
              type="search"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t.references.search}
              className="w-full rounded-xl border border-line bg-bg-deeper/70 py-3 pr-4 pl-10 text-fg placeholder:text-comment focus:border-purple focus:outline-none"
            />
          </label>
          <p aria-live="polite" className="font-mono text-sm text-comment">
            {t.references.count.replace('{n}', String(total))}
          </p>
        </div>

        <nav aria-label={t.references.groups} className="mt-6">
          <ul className="flex flex-wrap gap-2">
            {groups.map((g) => (
              <li key={g.id}>
                <a
                  href={`#${g.id}`}
                  className="inline-flex items-center gap-2 rounded-md border border-line bg-bg-deeper/70 px-2.5 py-1 font-mono text-xs text-fg transition-colors hover:border-purple"
                >
                  {g.title[lang]}
                  <span className="text-comment">{g.items.length}</span>
                </a>
              </li>
            ))}
          </ul>
        </nav>

        {groups.length ? null : <p className="mt-12 text-muted">{t.references.empty}</p>}

        {groups.map((g) => (
          <div key={g.id} id={g.id} className="mt-14 scroll-mt-24">
            <h2 className="text-2xl font-semibold tracking-tight text-fg sm:text-3xl">{g.title[lang]}</h2>
            <ul className="mt-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {g.items.map((i) => (
                <li key={i.name}>
                  <a
                    href={i.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="card group flex h-full flex-col rounded-xl p-4 transition-colors hover:border-purple/60"
                  >
                    <span className="flex items-start justify-between gap-3 font-semibold text-fg">
                      {i.name}
                      <ArrowUpRight className="mt-0.5 size-4 shrink-0 text-cyan transition-transform group-hover:-translate-y-0.5 group-hover:translate-x-0.5" aria-hidden="true" />
                    </span>
                    <span className="mt-1.5 text-sm leading-relaxed text-pretty text-muted">{i[lang]}</span>
                    <span className="mt-auto truncate pt-3 font-mono text-xs text-comment">{host(i.url)}</span>
                    <span className="sr-only">{t.references.newTab}</span>
                  </a>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
    </section>
  );
}
