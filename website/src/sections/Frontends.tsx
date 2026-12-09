'use client';

import { ArrowUpRight, BookOpen, Bot, Code2, FolderOpen, Package, Play, RefreshCw, Sparkles, type LucideIcon } from 'lucide-react';
import { useState } from 'react';
import { Reveal } from '@/components/Reveal';
import { SectionHeading } from '@/components/SectionHeading';
import { TubeShot } from '@/components/TubeShot';
import { useI18n } from '@/i18n/I18nProvider';
import { track } from '@/lib/analytics';
import type { Media } from '@/lib/media';
import { FRONTEND_VIDEOS, LINKS, REPO_URL } from '@/lib/site';

export const THEME_DOCS = `${LINKS.docs}/Themes`;
const SKILL_DOCS = `${LINKS.docs}/Themes#with-claude`;
const ESQUELETO_GUIDE = `${REPO_URL}/blob/main/fliperos-setup/gui/themes/esqueleto/README.md`;

const STEP_ICONS: LucideIcon[] = [FolderOpen, RefreshCw, Code2, Package];

function External({ href, children, className }: { href: string; children: React.ReactNode; className: string }) {
  const { t } = useI18n();
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" className={className}>
      {children}
      <ArrowUpRight className="size-4" aria-hidden="true" />
      <span className="sr-only">{t.a11y.external}</span>
    </a>
  );
}

function VideoCard({ video, cover, title, text }: { video: string; cover?: Media; title: string; text: string }) {
  const { t } = useI18n();
  const v = t.frontends.videos;
  const [playing, setPlaying] = useState(false);
  return (
    <article className="card overflow-hidden rounded-2xl">
      <div className="relative aspect-video w-full bg-bg-deeper">
        {playing ? (
          <iframe
            title={`${v.frameTitle}: ${title}`}
            src={`https://www.youtube-nocookie.com/embed/${video}?autoplay=1&rel=0`}
            allow="autoplay; encrypted-media; picture-in-picture; fullscreen"
            allowFullScreen
            className="absolute inset-0 size-full"
          />
        ) : (
          <button
            type="button"
            aria-label={`${v.play}: ${title}`}
            onClick={() => {
              track('video_play', { video });
              setPlaying(true);
            }}
            className="group absolute inset-0 grid place-items-center"
          >
            {cover ? (
              <span className="absolute inset-0 flex items-center justify-center">
                <span className="aspect-[4/3] h-full">
                  <TubeShot media={cover} sizes="(min-width: 1024px) 420px, 92vw" className="size-full rounded-none bg-transparent p-0 shadow-none" />
                </span>
              </span>
            ) : null}
            <span className="relative grid size-16 place-items-center rounded-full bg-pink pl-1 text-bg-deeper shadow-[0_0_0_8px,0_20px_50px_-10px] shadow-pink/25 transition group-hover:scale-105">
              <Play className="size-7 fill-current" aria-hidden="true" />
            </span>
          </button>
        )}
      </div>
      <div className="p-5">
        <h3 className="font-semibold text-fg">{title}</h3>
        <p className="mt-1.5 text-sm leading-relaxed text-muted">{text}</p>
      </div>
    </article>
  );
}

// No alto da página, logo depois do título: o atalho para fazer um tema.
export function ThemeCallout() {
  const { t } = useI18n();
  const m = t.frontends.maker;
  const s = t.frontends.skill;
  return (
    <div className="mx-auto max-w-7xl px-4 pb-12 sm:px-6 sm:pb-16 lg:px-8">
      <Reveal className="flex flex-col gap-4 rounded-2xl border border-pink/40 bg-gradient-to-r from-pink/10 via-bg-deep to-purple/10 p-5 sm:flex-row sm:items-center sm:justify-between sm:p-6">
        <div className="flex items-start gap-3">
          <span className="inline-flex size-10 shrink-0 items-center justify-center rounded-xl border border-pink/40 bg-pink/10 text-pink">
            <Sparkles className="size-5" aria-hidden="true" />
          </span>
          <div>
            <p className="font-semibold text-fg">{m.title}</p>
            <p className="mt-0.5 text-sm text-muted">{s.title}</p>
          </div>
        </div>
        <div className="flex flex-wrap gap-3">
          <a href="#make-a-theme" className="inline-flex items-center gap-2 rounded-xl bg-pink px-4 py-2 text-sm font-semibold text-bg-deeper transition hover:bg-fg">
            {m.kicker}
          </a>
          <External href={THEME_DOCS} className="inline-flex items-center gap-2 rounded-xl border border-line px-4 py-2 text-sm font-medium text-fg transition hover:border-pink hover:text-pink">
            {m.docs}
          </External>
        </div>
      </Reveal>
    </div>
  );
}

export function Frontends({ covers }: { covers: Record<string, Media | undefined> }) {
  const { t } = useI18n();
  const f = t.frontends;
  return (
    <>
      <section id="make-a-theme" aria-labelledby="make-a-theme-title" className="relative overflow-hidden py-20 sm:py-28">
        <div aria-hidden="true" className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-pink/40 to-transparent" />
        <div aria-hidden="true" className="glow-purple pointer-events-none absolute -top-40 -right-40 h-[500px] w-[700px]" />
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <Reveal>
            <article className="relative overflow-hidden rounded-3xl border border-pink/40 bg-gradient-to-br from-pink/10 via-bg-deep to-purple/10 p-6 sm:p-10">
              <div aria-hidden="true" className="glow-pink pointer-events-none absolute -bottom-32 -left-32 h-[360px] w-[520px]" />
              <div className="relative">
                <p className="inline-flex items-center gap-2 rounded-full border border-pink/50 bg-pink/15 px-3 py-1 font-mono text-xs font-semibold tracking-widest text-pink uppercase">
                  <Sparkles className="size-3.5" aria-hidden="true" />
                  {f.maker.badge}
                </p>
                <p className="mt-5 font-mono text-sm tracking-wide text-green">
                  <span aria-hidden="true" className="text-comment">
                    ${' '}
                  </span>
                  {f.maker.kicker.toLowerCase()}
                </p>
                <h2 id="make-a-theme-title" className="mt-2 text-3xl font-bold tracking-tight text-balance text-fg sm:text-4xl">
                  {f.maker.title}
                </h2>
                <p className="mt-4 max-w-3xl text-lg leading-relaxed text-muted">{f.maker.text}</p>

                <ol className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  {f.maker.steps.map((step, i) => {
                    const Icon = STEP_ICONS[i] ?? Code2;
                    return (
                      <li key={step.title} className="rounded-2xl border border-line bg-bg-deeper/60 p-5">
                        <div className="flex items-center gap-3">
                          <span className="inline-flex size-9 items-center justify-center rounded-lg border border-cyan/40 bg-cyan/10 text-cyan">
                            <Icon className="size-4" aria-hidden="true" />
                          </span>
                          <span className="font-mono text-xs text-comment">0{i + 1}</span>
                        </div>
                        <h3 className="mt-4 font-semibold text-fg">{step.title}</h3>
                        <p className="mt-1.5 text-sm leading-relaxed text-muted">{step.text}</p>
                      </li>
                    );
                  })}
                </ol>

                <div className="mt-8">
                  <p className="font-mono text-xs tracking-widest text-comment uppercase">{f.maker.sdkLabel}</p>
                  <ul className="mt-3 flex flex-wrap gap-2">
                    {f.maker.sdk.map((name) => (
                      <li key={name} className="rounded-md border border-line bg-bg-deeper/70 px-2.5 py-1 font-mono text-xs text-fg">
                        fliperos.{name}
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="mt-10 flex flex-col gap-5 rounded-2xl border border-green/40 bg-green/5 p-5 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex items-start gap-3">
                    <span className="inline-flex size-10 shrink-0 items-center justify-center rounded-xl border border-green/40 bg-green/10 text-green">
                      <BookOpen className="size-5" aria-hidden="true" />
                    </span>
                    <p className="max-w-xl text-sm leading-relaxed text-muted">{f.maker.docsNote}</p>
                  </div>
                  <div className="flex flex-wrap gap-3">
                    <External href={THEME_DOCS} className="inline-flex items-center gap-2 rounded-xl bg-green px-4 py-2.5 text-sm font-semibold text-bg-deeper transition hover:bg-fg">
                      {f.maker.docs}
                    </External>
                    <External href={ESQUELETO_GUIDE} className="inline-flex items-center gap-2 rounded-xl border border-line px-4 py-2.5 text-sm font-medium text-fg transition hover:border-green hover:text-green">
                      {f.maker.guide}
                    </External>
                  </div>
                </div>
              </div>
            </article>
          </Reveal>

          <Reveal className="mt-10">
            <article id="theme-skill" className="relative overflow-hidden rounded-3xl border border-orange/40 bg-gradient-to-br from-orange/10 via-bg-deep to-bg-deep p-6 sm:p-10">
              <div className="grid items-center gap-10 lg:grid-cols-[minmax(0,6fr)_minmax(0,5fr)]">
                <div>
                  <p className="inline-flex items-center gap-2 rounded-full border border-orange/50 bg-orange/15 px-3 py-1 font-mono text-xs font-semibold tracking-widest text-orange uppercase">
                    <Bot className="size-3.5" aria-hidden="true" />
                    {f.skill.badge}
                  </p>
                  <h2 className="mt-4 text-2xl font-bold tracking-tight text-fg sm:text-3xl">{f.skill.title}</h2>
                  <p className="mt-4 leading-relaxed text-muted">{f.skill.text}</p>
                  <ul className="mt-6 grid gap-4">
                    {f.skill.how.map((h) => (
                      <li key={h.title}>
                        <h3 className="font-semibold text-fg">{h.title}</h3>
                        <p className="mt-0.5 text-sm leading-relaxed text-muted">{h.text}</p>
                      </li>
                    ))}
                  </ul>
                  <External href={SKILL_DOCS} className="mt-8 inline-flex items-center gap-2 text-sm font-medium text-orange transition hover:text-fg">
                    {f.skill.cta}
                  </External>
                </div>
                <figure className="overflow-hidden rounded-xl border border-line bg-bg-deeper shadow-2xl shadow-black/40">
                  <div className="flex items-center gap-2 border-b border-line px-3 py-2">
                    <span aria-hidden="true" className="size-2.5 rounded-full bg-red/70" />
                    <span aria-hidden="true" className="size-2.5 rounded-full bg-yellow/70" />
                    <span aria-hidden="true" className="size-2.5 rounded-full bg-green/70" />
                    <span className="ml-2 truncate font-mono text-xs text-muted">{f.skill.terminal.path}</span>
                  </div>
                  <div className="p-5 font-mono text-sm leading-relaxed">
                    <p className="text-xs tracking-widest text-comment uppercase">{f.skill.promptLabel}</p>
                    <p className="mt-2 text-fg">
                      <span className="text-orange">&gt; </span>
                      {f.skill.prompt}
                    </p>
                    <p className="mt-5 text-comment">
                      <span className="text-green">●</span> {f.skill.terminal.skill}
                    </p>
                    <p className="pl-4 text-muted">{f.skill.terminal.files}</p>
                    <p className="mt-2 text-comment">
                      <span className="text-green">●</span> {f.skill.terminal.check}
                    </p>
                    <span aria-hidden="true" className="mt-3 inline-block h-4 w-2 animate-pulse bg-orange" />
                  </div>
                </figure>
              </div>
            </article>
          </Reveal>
        </div>
      </section>

      <section id="frontend-videos" aria-labelledby="frontend-videos-title" className="relative py-16 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading id="frontend-videos" kicker={f.videos.kicker} title={f.videos.title} />
          <div className="mt-12 grid gap-6 md:grid-cols-2">
            {FRONTEND_VIDEOS.map((v, i) => {
              const item = f.videos.items.find((it) => it.id === v.id);
              if (!item) return null;
              return (
                <Reveal key={v.id} delay={i * 60}>
                  <VideoCard video={v.video} cover={covers[v.cover]} title={item.title} text={item.text} />
                </Reveal>
              );
            })}
          </div>
        </div>
      </section>

      <section id="which-frontend" aria-labelledby="which-frontend-title" className="relative py-16 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <SectionHeading id="which-frontend" kicker={f.table.kicker} title={f.table.title} />
          <Reveal className="mt-10 overflow-x-auto rounded-2xl border border-line">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead className="bg-bg-deeper/70 font-mono text-xs tracking-wide text-comment uppercase">
                <tr>
                  {f.table.head.map((h) => (
                    <th key={h} scope="col" className="px-4 py-3 font-medium">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {f.table.rows.map((row) => (
                  <tr key={row[0]} className="border-t border-line">
                    {row.map((cell, i) =>
                      i === 0 ? (
                        <th key={i} scope="row" className="px-4 py-3 font-semibold text-fg">
                          {cell}
                        </th>
                      ) : (
                        <td key={i} className="px-4 py-3 text-muted">
                          {cell}
                        </td>
                      ),
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </Reveal>
          <Reveal className="mt-6">
            <External href={`${LINKS.docs}/Frontends`} className="inline-flex items-center gap-2 text-sm font-medium text-pink transition hover:text-fg">
              {f.table.cta}
            </External>
          </Reveal>
        </div>
      </section>
    </>
  );
}
