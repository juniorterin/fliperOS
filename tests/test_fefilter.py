"""O filtro do frontend (gui/fefilter.py) e o porte dele para o navegador
(gui/sdk/gamefilter.js: o tema em HTML e o painel web): a busca, os criterios
em cascata, os jogos semelhantes, o menu e o frontend.json. Os dois sao
comparados botao a botao, com o node."""
import copy
import json
import random
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUI = ROOT / 'fliperos-setup/gui'
sys.path.insert(0, str(GUI))

import fedata  # noqa: E402
import fefilter  # noqa: E402

MAME = {'key': 'mame', 'name': 'MAME', 'arcade': True, 'kind': 'arcade'}
MODEL2 = {'key': 'model2', 'name': 'Model 2', 'arcade': True, 'kind': 'arcade'}
SNES = {'key': 'snes', 'name': 'Super Nintendo', 'kind': 'console'}
AMIGA = {'key': 'amiga', 'name': 'Amiga', 'kind': 'computer'}
FILTERS = [
    {'name': 'All games', 'rules': [], 'sort_by': '', 'reverse': False, 'limit': 0},
    {'name': 'Favourites', 'rules': [{'field': 'Favourite', 'op': 'equals', 'what': '1'}]},
    {'name': 'Most played', 'rules': [], 'sort_by': 'PlayedCount', 'reverse': True, 'limit': 5},
    {'name': 'Capcom \u00a9', 'rules': [{'field': 'Manufacturer', 'op': 'contains', 'what': 'capcom'}], 'sort_by': 'Year'},
    {'name': 'No shooters', 'rules': [{'field': 'Category', 'op': 'contains', 'what': 'Shooter|Driving', 'exception': False},
                                     {'field': 'Category', 'op': 'not_contains', 'what': 'Shooter'}]},
    {'name': 'Nineties', 'rules': [{'field': 'Year', 'op': 'greater_than_or_equal', 'what': '1990'}]},
]


def game(name, title, year='', maker='', category='', system=MAME, **more):
    return dict({'Name': name, 'Title': title, 'Year': year, 'Manufacturer': maker, 'Category': category,
                 'CloneOf': '', 'Players': '2', 'Buttons': '6', 'Control': 'joystick (8-way)', 'Rotation': '0',
                 'Status': 'good', '_system': system}, **more)


def library():
    fight = 'Fighter / Versus'
    return [
        game('sf2', 'Street Fighter II: The World Warrior (World)', '1991', 'Capcom', fight, Series='Street Fighter', Favourite='1'),
        game('sf2ua', 'Street Fighter II: The World Warrior (USA)', '1991', 'Capcom', fight, CloneOf='sf2', Series='Street Fighter'),
        game('sf2ce', "Street Fighter II': Champion Edition (World)", '1992', 'Capcom', fight, Series='Street Fighter', PlayedCount='3', Rating='0.9'),
        game('ssf2', 'Super Street Fighter II (World)', '1993', 'Capcom', fight, Series='Street Fighter'),
        game('ssf2u', 'Super Street Fighter II (USA)', '1993', 'Capcom', fight, CloneOf='ssf2', Series='Street Fighter'),
        game('dstlk', 'Darkstalkers (Euro)', '1994', 'Capcom', fight, Rating='75'),
        game('1944', '1944: The Loop Master (Euro)', '2000', 'Capcom / Eighting / Raizing', 'Shooter / Flying Vertical',
             Buttons='2', Rotation='270'),
        game('ffight', 'Final Fight (World)', '1989', 'Capcom', "Beat'em Up", Buttons='3'),
        game('pacman', 'Pac-Man (Midway)', '1980', 'Namco (Midway license)', 'Maze / Collect', Buttons='0',
             Control='joystick (4-way)', Rotation='90'),
        game('pang', 'Pang (World)', '1989', 'Mitchell', 'Ball & Paddle', Buttons='1', Rating='3,5'),
        game('vf2', 'Virtua Fighter 2', '1994', 'Sega', 'Fighter / Versus', MODEL2, Buttons='3'),
        game('Pokemon', 'Pok\u00e9mon Stadium', '1999', 'Nintendo', 'Puzzle', SNES, Region='Japan, USA', Language='Ja,En'),
        game('Super Street Fighter II', 'Super Street Fighter II (Europe)', '1994', 'Capcom', 'Fighter', SNES, Region='Europe'),
        game('turrican', 'Turrican', '1990', 'Rainbow Arts', 'Platform', AMIGA, Buttons='1'),
    ]


def index(group='all', games=None):
    games = library() if games is None else games
    return fefilter.Index(games, copy.deepcopy(FILTERS), group)      # (o fedata guarda a regex na regra)


def names(games):
    return [g['Name'] for g in games]


def state(**kw):
    return fefilter.clean(kw)


class FilterLogicTests(unittest.TestCase):
    def test_the_search_looks_at_title_set_maker_and_year(self):
        ix = index()
        self.assertEqual(names(ix.apply(state(q='pokemon'))), ['Pokemon'])            # sem o acento
        self.assertEqual(names(ix.apply(state(q='POK\u00c9'))), ['Pokemon'])
        self.assertEqual(names(ix.apply(state(q='sf2ce'))), ['sf2ce'])
        self.assertEqual(names(ix.apply(state(q='street 1992'))), ['sf2ce'])          # todas as palavras, em campos diferentes
        self.assertEqual(names(ix.apply(state(q='raizing'))), ['1944'])
        self.assertEqual(names(ix.apply(state(q='  pac man '))), ['pacman'])
        self.assertEqual(len(ix.apply(state(q=' .-/ '))), len(ix.games))              # so pontuacao: nada a procurar

    def test_the_rating_counts_the_stars_the_screen_shows_and_up(self):
        ix = index()
        self.assertEqual(ix.values(state(), 'rating'), [('4', 2), ('3', 3), ('2', 3), ('1', 3)])    # 90, 75 (4 estrelas), 70
        self.assertEqual(names(ix.apply(state(crit={'rating': '4'}))), ['sf2ce', 'dstlk'])
        self.assertEqual((ix.text('rating', '5'), ix.text('rating', '4')), ('5 STARS', '4+ STARS'))

    def test_the_criteria_hold_together(self):
        ix = index()
        out = ix.apply(state(q='street', crit={'genre': 'Fighter', 'system': 'mame', 'year': '1993'}))
        self.assertEqual(names(out), ['ssf2', 'ssf2u'])
        out = ix.apply(state(crit={'maker': 'Capcom', 'rotation': 'Vertical'}))
        self.assertEqual(names(out), ['1944'])
        self.assertEqual(names(ix.apply(state(crit={'maker': 'Eighting'}))), ['1944'])
        self.assertEqual(names(ix.apply(state(crit={'maker': 'Namco'}))), ['pacman'])
        self.assertEqual(names(ix.apply(state(crit={'control': 'Joystick 4-way'}))), ['pacman'])
        self.assertEqual(names(ix.apply(state(crit={'played': 'played'}))), ['sf2ce'])

    def test_every_value_offered_has_games(self):
        ix = index()
        st = state(q='fighter', crit={'system': 'mame'})
        for criterion in ix.rows(st):
            for value, count in ix.values(st, criterion):
                trial = fefilter.clean(json.loads(json.dumps(st)))
                ix.set_value(trial, criterion, value)
                self.assertGreater(count, 0, (criterion, value))
                if criterion != 'kind':          # (o tipo tira o sistema junto)
                    self.assertEqual(len(fedata.tree(ix.apply(trial))), count, (criterion, value))

    def test_a_criterion_that_separates_nothing_does_not_show(self):
        rows = index('all').rows(state())
        self.assertIn('region', rows)
        mame = [g for g in library() if g['_system'] is MAME]
        rows = index(None, mame).rows(state())
        self.assertNotIn('region', rows)
        self.assertNotIn('status', rows)         # todos "good"
        self.assertIn('genre', rows)

    def test_where_the_system_rows_show(self):
        self.assertEqual(index('all').criteria[:2], ['kind', 'system'])
        for group in ('arcade', 'console', 'computer'):
            self.assertEqual(index(group).criteria[:2], ['system', 'genre'])
        self.assertEqual(index(None).criteria[0], 'genre')

    def test_the_system_follows_the_kind(self):
        ix = index()
        st = state(crit={'kind': 'arcade'})
        self.assertEqual([v for v, _ in ix.values(st, 'system')], ['mame', 'model2'])
        st = state(crit={'system': 'mame'})
        ix.set_value(st, 'kind', 'arcade')
        self.assertEqual(st['crit'], {'system': 'mame', 'kind': 'arcade'})
        ix.set_value(st, 'kind', 'console')
        self.assertEqual(st['crit'], {'kind': 'console'})
        self.assertEqual([v for v, _ in ix.values(state(crit={'system': 'mame'}), 'kind')], ['arcade', 'console', 'computer'])

    def test_similar_games(self):
        ix = index()
        out = names(ix.apply(state(similar='mame:sf2')))
        self.assertEqual(set(out[:3]), {'ssf2', 'ssf2u', 'sf2ce'})          # a mesma serie antes
        self.assertIn('dstlk', out)
        self.assertIn('vf2', out)
        self.assertEqual(out[out.index('ssf2') + 1], 'ssf2u')                         # o clone com o pai
        for other in ('sf2', 'sf2ua', 'pacman', 'pang', 'ffight', '1944', 'Pokemon', 'turrican'):
            self.assertNotIn(other, out)
        # Com os outros filtros por cima.
        self.assertEqual(names(ix.apply(state(similar='mame:sf2', crit={'system': 'model2'}))), ['vf2'])
        # Um jogo que saiu da lista: como se nao houvesse o semelhante.
        self.assertEqual(len(ix.apply(state(similar='mame:gone'))), len(ix.games))
        self.assertIsNone(fefilter.Menu(ix, state(similar='mame:gone')).state['similar'])

    def test_similar_games_stop_at_the_most_alike(self):
        many = [game('g%d' % i, 'Fight %d' % i, '1991', 'Maker', 'Fighter / Versus') for i in range(60)]
        ix = index(None, many)
        out = ix.apply(state(similar='mame:g0'))
        self.assertEqual(len(out), fefilter.SIMILAR_MAX)
        self.assertNotIn('g0', names(out))

    def test_the_same_maker_and_year_alone_are_not_alike(self):
        a = game('a', 'Tank Run', '1991', 'Capcom', 'Shooter / Tank')
        b = game('b', 'Quiz Time', '1991', 'Capcom', 'Quiz / Japan')
        self.assertLess(fefilter.similarity(a, b), fefilter.mmdata.SIMILAR_MIN)

    def test_genre_and_subgenre_are_one_row(self):
        ix = index()
        self.assertNotIn('category', ix.rows(state()))
        values = [v for v, _ in ix.values(state(), 'genre')]
        at = values.index('Fighter')
        self.assertEqual(values[at:at + 2], ['Fighter', 'Fighter / Versus'])     # o subgenero logo abaixo
        self.assertEqual(names(ix.apply(state(crit={'genre': 'Fighter / Versus'}))),
                         ['sf2', 'sf2ua', 'sf2ce', 'ssf2', 'ssf2u', 'dstlk', 'vf2'])
        self.assertEqual(len(ix.apply(state(crit={'genre': 'Fighter'}))), 8)
        m = fefilter.Menu(ix, state(), None)
        m.sel = m.lines.index('genre')
        m.act('b1')
        labels = [v['label'] for v in m.view()['values']]
        self.assertIn('  VERSUS', labels)
        self.assertEqual(ix.text('genre', 'Fighter / Versus'), 'FIGHTER / VERSUS')

    def test_most_played_is_a_played_value_in_order(self):
        games = library()
        for g, t in zip(games, (50, 0, 900, 30)):
            g['PlayedTime'] = str(t)
        ix = index('all', games)
        self.assertEqual(names(ix.apply(state(crit={'played': 'most'}))), ['sf2ce', 'sf2', 'ssf2'])
        self.assertIn(('most', 3), ix.values(state(), 'played'))

    def test_the_setup_filters_of_before_become_rows(self):
        self.assertEqual(state(saved='Favourites'), state(crit={'played': 'favourites'}))
        self.assertEqual(state(saved='Most Played'), state(crit={'played': 'most'}))
        self.assertEqual(state(saved='Capcom \u00a9'), state())
        self.assertEqual(state(crit={'category': 'Fighter / 2D'}), state(crit={'genre': 'Fighter / 2D'}))
        self.assertEqual(fefilter.join('Favourites', None, None), state(crit={'played': 'favourites'}))

    def test_the_config_keeps_its_old_keys(self):
        st = state(q='x', crit={'control': 'Trackball', 'genre': 'Maze'}, similar='mame:sf2')
        parts = fefilter.split(st)
        self.assertEqual(parts, (None, 'Trackball', {'q': 'x', 'similar': 'mame:sf2', 'crit': {'genre': 'Maze'}}))
        self.assertEqual(fefilter.join(*parts), st)
        self.assertEqual(fefilter.split(state()), (None, None, None))
        for bad in (None, 3, [], {'q': 4, 'crit': ['x'], 'similar': {}}, {'crit': {'genre': 5, 'other': 'x'}}):
            self.assertEqual(fefilter.clean(bad), state())


class FilterMenuTests(unittest.TestCase):
    def menu(self, st=None, group='all', seed='sf2', wide=False):
        ix = index(group)
        return fefilter.Menu(ix, st or state(), next(g for g in ix.games if g['Name'] == seed), wide)

    def press(self, menu, keys):
        return [menu.act(k) for k in keys.split()]

    def test_a_value_becomes_a_label_that_comes_off(self):
        m = self.menu()
        m.sel = m.lines.index('genre')
        self.assertEqual(self.press(m, 'b1 down b1'), [None, None, 'changed'])
        self.assertEqual((m.state['crit'], m.lines[m.sel]), ({'genre': 'Fighter'}, 'genre'))
        self.assertEqual(m.view()['chips'], ['FIGHTER'])
        m.sel = 0
        self.assertEqual(self.press(m, 'up b1'), [None, 'changed'])
        self.assertEqual((m.state, m.sel), (state(), 0))

    def test_typing_filters_at_each_letter(self):
        m = self.menu()
        m.act('b1')
        self.assertTrue(m.typing)
        for ch in 'sf2':
            self.assertEqual(m.act('char:' + ch), 'changed')
        self.assertEqual(m.count, 3)             # (sf2, sf2ce e ssf2; os clones embaixo)
        m.act('backspace')
        self.assertEqual(m.state['q'], 'sf')
        self.assertIsNone(m.act('b1'))           # (o cursor foi ao OK)
        self.assertFalse(m.typing)
        self.assertEqual(m.act('b2'), 'close')

    def test_the_dialog_previews_values_and_games(self):
        m = self.menu(wide=True)
        self.assertNotIn('values', m.view())
        self.assertIn('NAME', m.view()['hint'])
        m.sel = m.lines.index('maker')
        view = m.view()
        self.assertEqual((view['level'], view['values'][0]['label']), ('rows', 'ANY'))
        self.assertEqual(len(view['games']), view['count'])
        self.assertNotIn('games', self.menu().view())

    def test_clear_all(self):
        m = self.menu(state(q='x', similar='mame:sf2', crit={'genre': 'Maze', 'played': 'favourites'}))
        m.sel = m.lines.index('clear')
        self.assertEqual(m.act('b1'), 'changed')
        self.assertEqual(m.state, state())
        self.assertIsNone(m.act('b1'))


def random_library(rnd, n):
    words = ['Street', 'Fighter', 'Super', 'Pok\u00e9', 'Dragon', 'Ninja', 'Metal', 'II', 'Zero', 'Race', 'Puzzle', 'Ball']
    genres = ['Fighter / Versus', 'Fighter / 2D', 'Shooter / Gun', 'Driving', 'Maze / Collect', '', 'Platform']
    makers = ['Capcom', 'SNK', 'Capcom / Arika', 'Namco (Midway license)', 'Sega', '<unknown>', '']
    controls = ['joystick (8-way)', 'trackball', 'lightgun', 'joystick (4-way), pedal', 'only_buttons', 'doublejoy (8-way)',
                'stick', 'handle', '']
    out = []
    for i in range(n):
        g = game('set%d' % i, ' '.join(rnd.sample(words, rnd.randint(1, 4))) + rnd.choice(['', ' (World)', ' (USA) [b]', ' / Other']),
                 rnd.choice(['1980', '1991', '1992', '1999', '199?', '', '20xx']), rnd.choice(makers), rnd.choice(genres),
                 rnd.choice([MAME, MODEL2, SNES, AMIGA]), Players=rnd.choice(['1', '2', '1-4', '', '2P sim']),
                 Buttons=rnd.choice(['0', '1', '6', '']), Control=rnd.choice(controls), Rotation=rnd.choice(['0', '90', '270', '']),
                 Status=rnd.choice(['good', 'imperfect', 'preliminary', 'other']), Series=rnd.choice(['', '', 'Metal Slug', 'Zelda']),
                 Region=rnd.choice(['', 'USA', 'Japan, Europe']), Language=rnd.choice(['', 'En', 'En,Ja']),
                 Favourite=rnd.choice(['', '', '1']), PlayedCount=rnd.choice(['', '0', '4', '12']), PlayedTime=rnd.choice(['', '0', '60', '600', '3600']))
        if i and rnd.random() < .25:
            g['CloneOf'] = 'set%d' % rnd.randrange(n)
            g['_system'] = MAME
        out.append(g)
    return out


NODE = r'''
require(process.argv[1]);
const { GameFilter } = globalThis;
let text = "";
process.stdin.on("data", d => { text += d; }).on("end", () => {
  const out = JSON.parse(text).map(c => {
    const ix = new GameFilter.Index(c.games, c.filters, c.group, g => g._system);
    const menu = new GameFilter.Menu(ix, c.state, c.games[c.seed], c.wide);
    const shot = did => JSON.parse(JSON.stringify([did, menu.view(), menu.state, ix.apply(menu.state).map(g => g.Name),
      GameFilter.split(menu.state)]));
    const steps = [shot(null)];
    for (const k of c.keys) steps.push(shot(menu.act(k)));
    return steps;
  });
  process.stdout.write(JSON.stringify(out));
});
'''


@unittest.skipUnless(shutil.which('node'), 'sem node')
class FilterParityTests(unittest.TestCase):
    """O mesmo filtro no Python e no navegador: botoes ao acaso, a mesma tela,
    a mesma lista e o mesmo frontend.json a cada um."""

    def test_the_browser_gives_the_same_as_python(self):
        rnd = random.Random(7)
        keys = ['b1'] * 7 + ['down'] * 6 + ['up'] * 4 + ['left', 'right', 'b2', 'b3', 'b6', 'backspace', 'char:e', 'char:\u00e9', 'char: ']
        cases = []
        for n in range(40):
            games = library() if n % 8 == 0 else random_library(rnd, 60)
            cases.append({'games': games, 'filters': copy.deepcopy(FILTERS), 'group': rnd.choice(['all', 'arcade', None]),
                          'state': rnd.choice([{}, {'saved': 'Most Played', 'crit': {'genre': 'Fighter / 2D', 'control': 'Handle', 'category': 'x'}},
                                               {'similar': fefilter.game_id(games[3]), 'q': 's'}]),
                          'seed': rnd.randrange(len(games)), 'wide': rnd.random() < .5, 'keys': rnd.choices(keys, k=50)})
        done = subprocess.run(['node', '-e', NODE, '--', str(GUI / 'sdk/gamefilter.js')], input=json.dumps(cases),
                              capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(done.returncode, 0, done.stderr)
        for case, steps in zip(cases, json.loads(done.stdout)):
            ix = fefilter.Index(case['games'], case['filters'], case['group'])
            menu = fefilter.Menu(ix, case['state'], case['games'][case['seed']], case['wide'])
            for n, (key, got) in enumerate(zip([None] + case['keys'], steps)):
                did = menu.act(key) if key else None
                want = [did, menu.view(), menu.state, names(ix.apply(menu.state)), fefilter.split(menu.state)]
                self.assertEqual(json.loads(json.dumps(want)), got, (n, case['keys'][:n]))

    def test_the_lists_of_criteria_are_the_same(self):
        js = (GUI / 'sdk/gamefilter.js').read_text(encoding='utf-8')
        for kind in fedata.CONTROL_TYPES:
            self.assertIn('"%s"' % kind, js)
        for const in ('SIMILAR_MAX', 'SIMILAR_GENRE', 'SIMILAR_YEAR', 'SIMILAR_CONTROL', 'SIMILAR_PLAYERS', 'SIMILAR_YEARS'):
            self.assertIn('%s = %d' % (const, getattr(fefilter, const)), js)


if __name__ == '__main__':
    unittest.main()
