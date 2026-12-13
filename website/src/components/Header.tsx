'use client';

import { BookOpen, BookText, Menu, Send, Share2, X } from 'lucide-react';
import { DiscordIcon } from '@/components/DiscordIcon';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { localePath, pagePath } from '@/i18n';
import { useI18n } from '@/i18n/I18nProvider';
import { guideUrl, LINKS, PAGE_SLUGS, readmeUrl } from '@/lib/site';
import { GithubIcon } from './GithubIcon';
import { LanguageSwitch } from './LanguageSwitch';
import { LogoMark, Wordmark } from './Logo';
import { ShareDialog } from './ShareDialog';

export function Header() {
  const { t, locale } = useI18n();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const [shareOpen, setShareOpen] = useState(false);

  // A home e uma linha por página de detalhe; a ativa é a do endereço atual.
  const nav = [
    { href: localePath(locale), label: t.nav.home },
    ...PAGE_SLUGS.map((slug) => ({ href: pagePath(locale, slug), label: t.nav.pages[slug] })),
  ];
  const isActive = (href: string) => pathname.replace(/\/+$/, '') === href;

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && setOpen(false);
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open]);

  return (
    <>
    <a
      href="#main"
      className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-[60] focus:rounded-md focus:bg-purple focus:px-3 focus:py-2 focus:text-bg-deeper"
    >
      {t.a11y.skipToContent}
    </a>
    {/* No desktop o menu e uma coluna fixa a esquerda; no celular e no
        tablet, a barra de cima com o menu que abre. */}
    <aside
      aria-label={t.a11y.mainNav}
      className="fixed inset-y-0 left-0 z-50 hidden w-64 flex-col border-r border-line/70 bg-bg-deep/85 px-4 py-6 backdrop-blur-xl lg:flex"
    >
      <a href={localePath(locale)} className="flex items-center gap-2.5 px-3" aria-label="FliperOS">
        <LogoMark />
        <Wordmark />
      </a>
      <nav aria-label={t.a11y.mainNav} className="mt-8 flex-1 overflow-y-auto">
        <ul className="grid gap-1">
          {nav.map(({ href, label }) => (
            <li key={href}>
              <a
                href={href}
                aria-current={isActive(href) ? 'page' : undefined}
                className={`relative flex items-center rounded-lg px-3 py-2.5 text-sm transition-colors ${
                  isActive(href) ? 'bg-line/50 text-fg' : 'text-muted hover:bg-line/30 hover:text-fg'
                }`}
              >
                <span
                  aria-hidden="true"
                  className={`absolute inset-y-2 left-0 w-0.5 rounded-full bg-gradient-to-b from-purple to-pink transition-opacity ${
                    isActive(href) ? 'opacity-100' : 'opacity-0'
                  }`}
                />
                {label}
              </a>
            </li>
          ))}
          <li>
            <a
              href={guideUrl(locale)}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-2 rounded-lg px-3 py-2.5 text-sm text-cyan transition-colors hover:bg-line/30 hover:text-fg"
            >
              <BookOpen className="size-4" aria-hidden="true" />
              {t.nav.guide}
              <span className="sr-only">{t.a11y.external}</span>
            </a>
          </li>
        </ul>
      </nav>
      <div className="mt-6 grid gap-3 px-1">
        <div>
          <LanguageSwitch />
        </div>
        {/* Compartilhe, logo acima da wiki: abre o modal com os textos por rede. */}
        <button
          type="button"
          onClick={() => setShareOpen(true)}
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-pink/60 bg-pink/10 px-3.5 py-2 text-sm font-medium text-fg transition hover:border-pink hover:bg-pink/20 hover:shadow-[0_0_20px_-6px] hover:shadow-pink"
        >
          <Share2 className="size-4" aria-hidden="true" />
          {t.nav.share}
        </button>
        {/* A wiki do projeto, logo acima do GitHub. */}
        <a
          href={LINKS.docs}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-green/60 bg-green/10 px-3.5 py-2 text-sm font-medium text-fg transition hover:border-green hover:bg-green/20 hover:shadow-[0_0_20px_-6px] hover:shadow-green"
        >
          <BookText className="size-4" aria-hidden="true" />
          {t.nav.wiki}
          <span className="sr-only">{t.a11y.external}</span>
        </a>
        <a
          href={readmeUrl(locale)}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-purple/60 bg-purple/10 px-3.5 py-2 text-sm font-medium text-fg transition hover:border-purple hover:bg-purple/20 hover:shadow-[0_0_20px_-6px] hover:shadow-purple"
        >
          <GithubIcon className="size-4" />
          {t.nav.viewOnGithub}
          <span className="sr-only">{t.a11y.external}</span>
        </a>
        <a
          href={LINKS.telegram}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-cyan/60 bg-cyan/10 px-3.5 py-2 text-sm font-medium text-fg transition hover:border-cyan hover:bg-cyan/20 hover:shadow-[0_0_20px_-6px] hover:shadow-cyan"
        >
          <Send className="size-4" aria-hidden="true" />
          {t.nav.telegram}
          <span className="sr-only">{t.a11y.external}</span>
        </a>
        <a
          href={LINKS.discord}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center justify-center gap-2 rounded-lg border border-discord/60 bg-discord/10 px-3.5 py-2 text-sm font-medium text-fg transition hover:border-discord hover:bg-discord/20 hover:shadow-[0_0_20px_-6px] hover:shadow-discord"
        >
          <DiscordIcon className="size-4" />
          {t.nav.discord}
          <span className="sr-only">{t.a11y.external}</span>
        </a>
      </div>
    </aside>
    <header
      className={`fixed inset-x-0 top-0 z-50 border-b backdrop-blur-xl transition-colors duration-300 lg:hidden ${
        scrolled || open ? 'border-line/70 bg-bg-deep/80' : 'border-transparent bg-bg-deep/30'
      }`}
    >
      <div className="flex h-16 w-full items-center gap-4 px-4 sm:px-6">
        <a href={localePath(locale)} className="flex items-center gap-2.5" aria-label="FliperOS">
          <LogoMark />
          <Wordmark />
        </a>

        <div className="ml-auto flex items-center gap-2 sm:gap-3">
          <LanguageSwitch />
          <a
            href={readmeUrl(locale)}
            target="_blank"
            rel="noopener noreferrer"
            className="hidden items-center gap-2 rounded-lg border border-purple/60 bg-purple/10 px-3.5 py-2 text-sm font-medium text-fg transition hover:border-purple hover:bg-purple/20 hover:shadow-[0_0_20px_-6px] hover:shadow-purple sm:inline-flex"
          >
            <GithubIcon className="size-4" />
            {t.nav.viewOnGithub}
            <span className="sr-only">{t.a11y.external}</span>
          </a>
          <button
            type="button"
            className="inline-flex size-10 items-center justify-center rounded-lg border border-line text-fg lg:hidden"
            aria-expanded={open}
            aria-controls="mobile-nav"
            aria-label={open ? t.a11y.closeMenu : t.a11y.openMenu}
            onClick={() => setOpen((v) => !v)}
          >
            {open ? <X className="size-5" aria-hidden="true" /> : <Menu className="size-5" aria-hidden="true" />}
          </button>
        </div>
      </div>

      <nav
        id="mobile-nav"
        aria-label={t.a11y.mainNav}
        hidden={!open}
        className="max-h-[calc(100dvh-4rem)] overflow-y-auto border-t border-line/70 bg-bg-deep/95 px-4 pt-2 pb-5 lg:hidden"
      >
        <ul className="grid gap-1">
          {nav.map(({ href, label }) => (
            <li key={href}>
              <a
                href={href}
                onClick={() => setOpen(false)}
                aria-current={isActive(href) ? 'page' : undefined}
                className={`flex items-center justify-between rounded-lg px-3 py-3 text-base ${
                  isActive(href) ? 'bg-line/50 text-fg' : 'text-muted'
                }`}
              >
                {label}
                <span aria-hidden="true" className="font-mono text-xs text-comment">
                  {href}
                </span>
              </a>
            </li>
          ))}
          <li>
            <a
              href={guideUrl(locale)}
              target="_blank"
              rel="noopener noreferrer"
              onClick={() => setOpen(false)}
              className="flex items-center gap-2 rounded-lg px-3 py-3 text-base text-cyan"
            >
              <BookOpen className="size-4" aria-hidden="true" />
              {t.nav.guide}
              <span className="sr-only">{t.a11y.external}</span>
            </a>
          </li>
        </ul>
        <button
          type="button"
          onClick={() => {
            setOpen(false);
            setShareOpen(true);
          }}
          className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg border border-pink/60 bg-pink/10 px-4 py-3 font-medium text-fg"
        >
          <Share2 className="size-4" aria-hidden="true" />
          {t.nav.share}
        </button>
        <a
          href={LINKS.docs}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-2 flex items-center justify-center gap-2 rounded-lg border border-green/60 bg-green/10 px-4 py-3 font-medium text-fg"
        >
          <BookText className="size-4" aria-hidden="true" />
          {t.nav.wiki}
          <span className="sr-only">{t.a11y.external}</span>
        </a>
        <a
          href={readmeUrl(locale)}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-2 flex items-center justify-center gap-2 rounded-lg bg-purple px-4 py-3 font-medium text-bg-deeper"
        >
          <GithubIcon className="size-4" />
          {t.nav.viewOnGithub}
          <span className="sr-only">{t.a11y.external}</span>
        </a>
        <a
          href={LINKS.telegram}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-2 flex items-center justify-center gap-2 rounded-lg border border-cyan/60 bg-cyan/10 px-4 py-3 font-medium text-fg"
        >
          <Send className="size-4" aria-hidden="true" />
          {t.nav.telegram}
          <span className="sr-only">{t.a11y.external}</span>
        </a>
        <a
          href={LINKS.discord}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-2 flex items-center justify-center gap-2 rounded-lg border border-discord/60 bg-discord/10 px-4 py-3 font-medium text-fg"
        >
          <DiscordIcon className="size-4" />
          {t.nav.discord}
          <span className="sr-only">{t.a11y.external}</span>
        </a>
      </nav>
    </header>
    <ShareDialog open={shareOpen} onClose={() => setShareOpen(false)} />
    </>
  );
}
