# dictionnaire

Quatre dictionnaires pour les Vietnamiens qui apprennent l'anglais et le
français : Anh–Việt, Pháp–Việt, Việt–Anh et Việt–Pháp. Pour Dictionary.app, et pour
l'app et le site [Reindoo](https://github.com/quanghuynt14/reindoo).

Ils ne demandent rien à personne au moment où on les consulte : pas de modèle
de langue, pas de requête réseau, pas de clé d'API. Le contenu est compilé une
fois, et lu depuis le disque.

**Les entrées sont écrites par une IA**, Claude, puis relues par un second
Claude. Aucun humain ne les a toutes relues : il reste sans doute des fautes.

## Installer

```bash
curl -fsSL https://raw.githubusercontent.com/quanghuynt14/dictionnaire/HEAD/scripts/install.sh | sh
```

Une dizaine de secondes. Rien à compiler : un bundle
`.dictionary` est un dossier de **données**, pas un programme — ni Python, ni le
DDK, ni Rosetta, ni les sources, qui ne servent qu'à le *fabriquer*.

Il reste **une chose, à faire une seule fois**, et qu'aucun script ne peut faire
à votre place : ouvrez Dictionnaire.app > Réglages, cochez « Pháp–Việt »,
« Anh–Việt », « Việt–Pháp » et « Việt–Anh », ou seulement ceux qui vous servent,
et remontez-les au-dessus des dictionnaires d'Apple. Rien ne les
consultera avant.

Ensuite, ⌃⌘D sur n'importe quel mot, n'importe où dans macOS.

<details>
<summary>Sans le tube, ou hors ligne</summary>

Le même script accepte un dossier d'archives — celles de la
[dernière version](https://github.com/quanghuynt14/dictionnaire/releases/latest),
ou celles que `make dist` fabrique ici :

```bash
sh install.sh                 # les .zip posés à côté
sh install.sh ~/Downloads     # ou dans le dossier indiqué
```

Posé à côté, il ne cherche que **ses** archives, par leur nom. Il cherchait
n'importe quel `*.dictionary.zip`, et rangé dans un dossier qui en contenait
un autre il installait celui-là en annonçant une réussite. Un dossier passé en
argument garde l'ancien comportement : là, c'est un choix explicite.

Il refait les deux gestes qui comptent, et pour lesquels il y a des raisons
écrites dans son en-tête : `rm -rf` avant `ditto`, sinon macOS garde un index
périmé et le dictionnaire disparaît de la fenêtre de consultation ; et un
`pkill -f` sur les services XPC de consultation, que `killall` ne reconnaît
pas. Il enlève aussi la quarantaine d'un fichier téléchargé.

</details>

### À côté

[**conjugaison**](https://github.com/quanghuynt14/conjugaison) donne la
*forme* — 2 004 verbes, 77 277 formes, une conjugaison inversée. Les deux
s'installent côte à côte : `allions` ouvre sa traduction ici, sa conjugaison
là. C'est pourquoi les pages de verbe de ce dictionnaire renvoient à
« Conjugaison française » au lieu de recopier quarante-cinq cases.

## Ce qu'ils savent faire

Chercher la forme qu'on vient de lire, pas seulement la vedette.

```
allions   →  aller     imparfait de l'indicatif, 1ʳᵉ pers. plur.
          →  allier    présent de l'indicatif, 1ʳᵉ pers. plur.
prises    →  prendre, pris, prise, priser
went      →  go
saw       →  see
```

Une forme qui mène à plusieurs mots ouvre **une page qui les porte tous** : la
fenêtre de survol ne rend qu'une entrée par dictionnaire, et n'en montrer qu'un
serait une demi-réponse.

## Les entrées

Rien n'y vient du Wiktionnaire ni d'un autre dictionnaire : ni sens, ni
exemples, ni prononciation, ni liens. Claude a écrit chaque entrée, un second
Claude l'a relue.

| | Pháp–Việt | Việt–Pháp | Anh–Việt |
|---|---|---|---|
| vedettes | 10 182 | 9 805 | 15 850 |
| fichier | `data/fr-vi.jsonl` | `data/vi-fr.jsonl` | `data/en-vi.jsonl` |
| règles d'écriture | `data/frvi-brief.md` | `data/frvi-brief.md` | `data/envi-brief.md` |

- `scripts/frvi.py` et `scripts/envi.py` : les rangs, les lots et le contrôle ;
- `scripts/ipa_fr.py`, `scripts/ipa_en.py` : la prononciation, tirée de Lexique
  et du CMUdict, puis corrigée ;
- `scripts/emit_frvi.py` : ce que lisent l'app, le site, Dictionary.app et D1 ;
- `scripts/emit_va.py` : Việt–Anh pour Dictionary.app, tiré de l'anglais que
  porte déjà `data/vi-fr.jsonl` ;
- `data/histoires.jsonl` : les conversations de l'onglet « Trò chuyện ».

Il n'y a que les mots courants. Un mot rare ne s'y trouve pas.

`make mongo LANG=fr` (ou `vi`, `en`) lance `emit_frvi.py`, pas `normalize.py`.

Une ligne `skip` n'est pas une entrée. Quand elle dit de quel mot elle est la
forme, la graphie, l'abréviation ou la faute de frappe, elle devient une clé
qui y mène : « cet » → ce, « hi vọng » → hy vọng, « hiều » → hiểu et nhiều.
Les autres (noms propres, éléments de composés) ne donnent rien.

Ce que `morph_vi.py` ajoute aux vedettes vietnamiennes :

- **sans accents** : « an » mène à ăn, án, ấn, ẩn, les plus fréquents d'abord ;
- **la place du ton** : « hoà » mène à « hòa ».

`data/reindoo-vi.jsonl` et `data/edits-fr.jsonl`, d'avant ce passage, ne sont
plus lus.

### Trung–Việt, pour le chinois

Un quatrième, à l'essai aussi : des mots chinois (mandarin), expliqués en
vietnamien. Il nourrit « Reindoo Hán ». Même méthode que Việt–Pháp :

1. **le Wiktionnaire vietnamien**, sections « Tiếng Quan Thoại » et « Tiếng
   Trung Quốc » — la langue du dictionnaire, 7 000 mots environ ;
2. **le Wiktionnaire anglais**, section « Chinese », affiché tel quel et
   marqué EN.

```bash
python3 scripts/fetch.py --lang zh             # les sources de zh seulement
python3 scripts/fetch.py --lang zh --limit 30000   # un échantillon, pour un petit disque
make mongo LANG=zh                              # → build/mongo-zh.ndjson
```

Le dump anglais pèse 1,2 Go. `fetch.py` le filtre pendant qu'il arrive
(`morph_zh.slim`) : le mandarin seulement, et les champs qu'on lit. Il ne
touche jamais le disque en entier. `fetch.py` sans `--lang` ne le télécharge
pas ; la CI le construit en entier (`.github/workflows/zh.yml`).

Ce que le pipeline fait propre à cette langue (`morph_zh.py`) :

- **une entrée par mot**, sous la forme simplifiée : « 學 » et « 学 » sont une
  page. Le lien vient du wiki (la page simplifiée renvoie à la traditionnelle) ;
  OpenCC ne sert qu'à choisir laquelle afficher. L'autre graphie mène à la
  page ;
- **le pinyin** remplit `ipa`. On le cherche avec ou sans tons, collé ou en
  syllabes, ou les tons en chiffres : « zhōngguó », « zhongguo », « zhong
  guo », « zhong1guo2 » mènent à 中国 ;
- **la lecture Hán Việt** (`hanviet`) : « học » pour 学, « Trung Quốc » pour
  中国. Elle vient de la section vietnamienne du Wiktionnaire anglais. Un mot
  sans lecture notée se compose caractère par caractère, si chacun n'en a
  qu'une ;
- **le mandarin seulement** : un sens marqué cantonais, hokkien, wu… est
  écarté.

Champs en plus dans `mongo-zh.ndjson`, ignorés par qui ne les lit pas :
`hanviet`, `traditional`, `variants`, et `pinyin` sur chaque exemple.

Les mots fréquents que le Wiktionnaire vietnamien n'a pas — 842 des 1 000
premiers n'ont que des sens anglais — reçoivent des sens vietnamiens écrits
par Claude : `data/han-zh.jsonl`. `emit_mongo` les place devant les sens [EN],
avec `"source": "reindoo"`, comme les entrées de Việt–Pháp.

### Việt–Trung, le sens inverse

Un cinquième : des mots vietnamiens, traduits en chinois. Aucun dictionnaire
libre ne fait ce chemin. Les entrées sont donc écrites par Claude sur preuves
(Wiktionnaires, TED, Tatoeba), puis relues par un second Claude — la méthode
mesurée dans `research/vi-zh-study`. Elles sont dans `data/han-vz.jsonl`,
chacune marquée `"by": "claude"`.

```bash
python3 scripts/fetch.py --lang vz
make mongo LANG=vz      # → build/mongo-vz.ndjson
```

Le dictionnaire ne contient que ces vedettes. Sous leurs sens viennent ceux
du Wiktionnaire anglais, marqués EN.

Chaque équivalent porte une étiquette, calculée sur les sources, jamais par
le rédacteur :

- **« Wiktionary ✓ »** : un Wiktionnaire donne aussi cette traduction ;
- **« Kho câu ✓ »** : le corpus TED l'atteste (au moins 3 cooccurrences,
  dans les 20 premières) ;
- **aucune** : Claude l'a écrite, personne ne l'a vérifiée. Le texte du sens
  le dit : « 别人 biérén (chưa đối chiếu) ».

Champs en plus : `equivalents` (les équivalents un par un, avec leurs
étiquettes) et `by` sur chaque sens écrit ; `etymon` (le mot chinois d'où vient
un mot Hán Việt — une étymologie, pas une traduction) et `by` sur l'entrée.
Les exemples ne viennent jamais de TED, dont la licence interdit la
publication : ils sont écrits pour l'entrée ou repris de Tatoeba.

Bâtir Trung–Việt en local sans le dump entier, pour vérifier des entrées
écrites : `fetch.py --lang zh --words FICHIER` ne garde que les vedettes
listées (avec leurs graphies traditionnelles). Supprimer ensuite
`data/sources/kaikki-zh-en.jsonl` : `fetch.py` le croirait complet.

## Reconstruire depuis les sources

Rien de tout ça n'est nécessaire pour *se servir* du dictionnaire — seulement
pour le refaire, ou pour le modifier.

```bash
make fetch                 # les sources, et data/sources.lock qui dit lesquelles
make install               # → Pháp-Việt.dictionary
make install LANG=en       # → Anh-Việt.dictionary
make both                  # les trois
```

Sur Apple Silicon, les binaires du DDK sont x86_64 :
`softwareupdate --install-rosetta --agree-to-license`.

```bash
make check LANG=en    # la clé est-elle dans le XML, et mène-t-elle au bon mot ?
make verify LANG=en   # le bundle installé sait-il y répondre ?  ← celui qui compte
```

## Fabriquer les archives

```bash
make dist        # → dist/ : les trois .zip en ASCII, et install.sh
make release     # publie une version datée sur GitHub
```

Les archives portent un slug ASCII — `phap-viet`, `anh-viet` — et non le nom
du bundle : GitHub remplace tout caractère non-ASCII du nom d'un fichier de
version par un point, et « Pháp-Việt.dictionary.zip » y devient
« Phap-Vi.t.dictionary.zip », dont l'URL rend 404. L'installateur lit donc le
nom du dictionnaire *dans* l'archive.

## Le site

Le second shell. Le même `lexicon-LL.jsonl` sort en NDJSON, et c'est *practice*
qui l'ingère avec son pilote et ses identifiants — le dictionnaire décide du
contenu, l'application décide de sa base.

```bash
make mongo LANG=fr           # → build/mongo-fr.ndjson
cd ../practice && node --env-file .env \
  packages/server/src/scripts/seedLexicon.ts ../dictionnaire/build/mongo-fr.ndjson
```

Le chargement est idempotent : il remplace une langue au lieu d'y ajouter, et
pose les index sans lesquels chaque recherche balaierait 165 000 documents.
`--keep-ids` met à jour au lieu de recharger, ce qui préserve les `_id` — donc
l'historique et les favoris — au prix de la vitesse.

Deux collections. `dictionary` garde la forme que practice lisait déjà, parce
que l'historique et les favoris pointent ses `_id` : on la remplit, on ne la
refait pas. `dictionary_forms` est nouvelle, et c'est elle qui manquait au
site — « allions » n'y donnait rien alors que le bundle le résout depuis
Verbiste.

## Les sources

Un dictionnaire, ici, c'est **du sens** et **de la morphologie**, et les deux ne
viennent jamais du même endroit.

### Le sens

| | Source | Licence |
|---|---|---|
| fr, vi, en | nos entrées, écrites par Claude | — |
| zh | [Wiktionnaire vietnamien](https://vi.wiktionary.org), extrait par [kaikki.org](https://kaikki.org/viwiktionary/), sections « Tiếng Quan Thoại » et « Tiếng Trung Quốc » ; puis le [Wiktionary anglais](https://en.wiktionary.org), section « Chinese » (et « Vietnamese » pour les lectures Hán Việt) | CC BY-SA 4.0 |
| zh | [FrequencyWords](https://github.com/hermitdave/FrequencyWords) (OpenSubtitles, zh_cn) pour le rang | CC BY-SA 4.0 |
| zh | [OpenCC](https://github.com/BYVoid/OpenCC), table traditionnel → simplifié | Apache 2.0 |

### La morphologie

Les entrées ne donnent pas leurs formes fléchies. Chaque langue a donc son module, et c'est
le seul endroit où les dictionnaires diffèrent vraiment.

| | Source | Ce qu'elle donne |
|---|---|---|
| fr | [Verbiste](http://sarrazip.com/dev/verbiste.html) | 146 modèles qui **engendrent** le paradigme complet de 7 011 verbes |
| fr | [Lexique 3.83](http://www.lexique.org), Boris New et Christophe Pallier, CC BY-SA 4.0 ; réduit à neuf colonnes dans `data/lexique-383.tsv.gz` (`lexique.py`), même licence | les pluriels, les féminins, la fréquence et la prononciation |
| en | exceptions de **WordNet 3.0** | 5 940 irréguliers, à la main |
| en | **des règles** | pluriels, `-s`, `-ing`, `-ed`, `-er`, `-est` |
| en | [FrequencyWords](https://github.com/hermitdave/FrequencyWords) | la fréquence |
| en | [wikipedia-word-frequency](https://github.com/IlyaSemenov/wikipedia-word-frequency) et les [listes de Peter Norvig](https://norvig.com/ngrams/) (Google Web 1T) | choisir les mots de l'écrit à ajouter ; rien n'en est copié |
| en | [CMUdict](https://github.com/cmusphinx/cmudict) | la prononciation américaine |

### La même leçon, deux fois

Les deux langues ont d'abord eu une base d'occurrences, et les deux l'ont perdue
pour la même raison.

**Lexique**, français, n'atteste que ce que ses corpus contiennent : **10,1
formes par verbe** là où un paradigme en compte ~45, 56 % des verbes sous les
dix formes, huit verbes complets sur 6 399. « allions » y figure sous *aller* et
nulle part sous *allier*. Verbiste, génératif, les a toutes.

**UniMorph**, anglais, a l'air plus gros — 189 780 formes contre 5 940 — et rate
« children », « was », « were », « feet », « geese », en rangeant « ran » sous
*rin*, un verbe dialectal rare. Les listes de WordNet, mille fois plus petites
et faites à la main, ont tout bon.

Deux fois la même conclusion : **le volume ne dit rien de la justesse**, et un
dictionnaire qu'on interroge en tapant la forme qu'on vient de lire a besoin de
paradigmes engendrés, pas de fréquences observées.

Côté anglais, les règles engendrent, et WordNet **tait** la règle là où il a
rempli la case : sans ça on écrivait « goed » à côté de « went ». Le
redoublement de consonne ne s'applique qu'aux monosyllabes — « stop » →
« stopped » se décide sur l'accent tonique, que rien ici ne connaît, et
« visitted » serait une clé fausse.

## Corriger une entrée

Un bundle `.dictionary` est compilé et en lecture seule : toute correction veut
dire recompiler. On corrige la ligne du mot dans `data/fr-vi.jsonl`,
`data/vi-fr.jsonl` ou `data/en-vi.jsonl`. L'app, le site et Dictionary.app la
prennent à leur prochaine construction.

## Le découpage des entrées

**Une entrée par vedette, plusieurs clés par entrée** — l'inverse de
[conjugaison](../conjugaison), et pour une raison précise. Conjugaison indexe par
forme parce que sa réponse dépend de la forme tapée. Un dictionnaire n'a pas ce
problème : « allions » et « irions » veulent tous deux la page d'« aller ».
Apple sait faire, et `d:title` décide de l'étiquette dans la liste de résultats —
« allions (aller) ».

Ce que ça coûte : conjugaison produit 580 Mo de XML pour 2 000 verbes, parce que
chaque forme réémet le paradigme.

### Sauf pour les formes ambiguës, qui ont leur page

Une exception, et elle vient d'une mesure. La **fenêtre de survol** — ⌃⌘D, celle
qu'on utilise vraiment — ne rend qu'**une entrée par dictionnaire**.
`DCSCopyRecordsForSearchString` rendait bien les deux enregistrements de
« allions » ; `DCSCopyTextDefinition`, qui est ce que la fenêtre appelle, n'en
rendait qu'un — aller, parce qu'il sort le premier du fichier. La liste de
Dictionary.app montrait les deux mots. Le survol, jamais.

C'est la limite du découpage par vedette, et c'est exactement celle que
conjugaison contourne en découpant par forme : « le haut de la page ne peut pas
savoir quelle forme vous avez tapée ». On applique donc ce découpage-là, mais
seulement aux **3,7 % de clés qui en ont besoin** : une page par forme ambiguë,
qui possède la clé seule et rassemble tous les mots qu'elle atteint.

```
allions          2 mots
  aller          Đi.  « Aller à pied » — đi bộ
  allier         Pha, trộn (để chế hợp kim).  « Allier l'or avec l'argent »
```

L'analyse de la forme n'y est pas — « imparfait de l'indicatif, première
personne du pluriel ». La page répond à « quels mots est-ce que je viens de
lire », et deux vedettes y répondent. *Quelle case de quel verbe* est une autre
question, et elle a déjà son dictionnaire sur la même machine.

Même règle sur les entrées ordinaires : les formes fléchies d'un nom ou d'un
adjectif se lisent sur une ligne, sans leur analyse, à côté des synonymes et
des dérivés — c'est la même sorte de renvoi.

```
chat
  Danh từ    Mèo
  Danh từ    Trò chuyện, tán gẫu
  Các dạng   chats, chatte, chattes
  Đồng nghĩa tchat
  Cụm từ     à bon chat, bon rat, avoir un chat dans la gorge…  +47
```

10 355 pages, 5 020 vedettes absorbées, et le corps duplique 9,4 Mo. Les 96,3 %
restants ne bougent pas : leur clé reste sur la vedette, leur corps n'est écrit
qu'une fois. Depuis, **une clé n'appartient qu'à une entrée** — c'est ce que
`make check` vérifie, avec la contrepartie qu'aucune vedette ne doit devenir
inatteignable.

Les tableaux de conjugaison ne sont pas recopiés. Ils sont déjà installés sur la
même machine, dans « Conjugaison française », et la page renvoie à lui.

## Ce qui a été repris de conjugaison sans discuter

Ces quatre lignes ont chacune coûté une séance là-bas. Elles sont dans le
Makefile avec leur explication :

- `-v 10.11`, sinon les macOS récents ne lisent plus le bundle
- `preserve_unused_ref_id_in_reference_index=1`, sinon toute recherche ramène la
  première entrée du fichier
- `rm -rf` avant `ditto`, sinon macOS garde un index périmé et le dictionnaire
  disparaît de la fenêtre de consultation
- `pkill -f LookupViewService`, parce que `killall` ne reconnaît pas les services
  XPC et sort sans rien dire
