# Pháp–Việt et Việt–Pháp : la consigne de rédaction

Ce que lit chaque rédacteur et chaque relecteur, Claude ou humain. Les deux
dictionnaires ne contiennent que ces entrées.

## Ce qu'on n'utilise pas

**Aucun Wiktionnaire**, dans aucune langue : ni pour le lire, ni pour vérifier,
ni de mémoire en le citant. Pas de recherche web. Le rédacteur écrit avec ce
qu'il sait des deux langues, et avec le dossier de preuves de la vedette
(`build/frvi/evidence/LL/<mot>.md`).

Le dossier contient :

- **ce que le corpus aligne en face** : les mots que les sous-titres traduisent
  le plus souvent en face de la vedette. Une piste, pas une vérité : les
  sous-titres sont souvent mal alignés ;
- **des paires de sous-titres** : des preuves de l'usage. **On ne les recopie
  jamais**, même retouchées : elles ne sont pas publiables ;
- **des paires Tatoeba** : des preuves aussi. **On ne les recopie plus**
  (décision du 21 décembre 2026) : tous les exemples sont écrits pour ici.

## Les deux fichiers

Une entrée par ligne, en JSON, UTF-8. `by` vaut `"claude"`, `added` la date du
jour. Le rédacteur ne pose **jamais** `labels` ni `corpus` : `frvi.py label`
les calcule.

### Pháp–Việt — `data/fr-vi.jsonl`

Le lecteur est vietnamien : tout ce qui n'est pas du français est en
vietnamien.

```json
{"word": "tendre", "by": "claude", "added": "2026-12-12", "senses": [
  {"pos": "Tính từ", "vi": [{"w": "dịu dàng"}, {"w": "âu yếm"}],
   "hint": "nói về người, cử chỉ",
   "examples": [{"fr": "Elle a un regard tendre.", "vi": "Cô ấy có ánh mắt dịu dàng.", "source": "claude"}],
   "note": ""},
  {"pos": "Động từ", "vi": [{"w": "căng"}, {"w": "giăng"}], "hint": "làm cho thẳng ra",
   "examples": [...], "note": ""}]}
```

- `pos` : Danh từ, Động từ, Tính từ, Phó từ, Đại từ, Giới từ, Liên từ, Thán
  từ, Mạo từ, Từ hạn định, Số từ, Cụm từ.
- `genre` (sur chaque sens de nom, à côté de `pos`) : `"m"`, `"f"` ou `"m/f"`.
  Un apprenant en a besoin à chaque nom. Un nom qui a un féminin à lui
  (`réalisateur`, `réalisatrice`) est `"m"`, et la note nomme le féminin.
- `vi` : les équivalents, du plus courant au plus rare, 1 à 4. Seulement des
  mots qu'un traducteur écrirait ; aucune explication dedans.
- `hint` : quand le mot a plusieurs sens, ce qui distingue celui-ci, en
  quelques mots. Sinon `""`.
- `register` (facultatif) : `["thân mật"]`, `["thông tục"]`, `["trang trọng"]`,
  `["cổ"]`, `["chuyên ngành"]`.

### Việt–Pháp — `data/vi-fr.jsonl`

Le lecteur est francophone : tout ce qui n'est pas du vietnamien est en
français.

```json
{"word": "bảo trọng", "by": "claude", "added": "2026-12-12", "senses": [
  {"pos": "Verbe", "sense": "", "fr": [{"w": "prendre soin de soi"}, {"w": "se ménager"}],
   "register": ["soutenu"],
   "examples": [{"vi": "Anh đi đường bảo trọng nhé.", "fr": "Fais attention à toi en route.", "source": "claude"}],
   "note": "Formule d'adieu, pour quelqu'un qui part loin ou vers un danger. Plus grave que « giữ gìn sức khỏe »."}]}
```

- `pos` : Nom, Verbe, Adjectif, Adverbe, Pronom, Déterminant, Préposition,
  Conjonction, Interjection, Particule, Classificateur, Numéral, Locution.
  `Déterminant` pour ce qui se place devant un nom pour le délimiter (`mỗi`,
  `mọi`, `bất cứ`, `các`), comme `Từ hạn định` côté Pháp–Việt.
- `clf` (noms seulement, quand il y en a un d'usage) : `"con"`, `"cái"`,
  `"quyển"`…
- `sense` : quand le mot a plusieurs sens, ce qui distingue celui-ci, en
  quelques mots. Sinon `""`.
- `fr` : les équivalents, 1 à 4, comme `vi` plus haut.
- `register` (facultatif) : `["familier"]`, `["vulgaire"]`, `["soutenu"]`,
  `["vieilli"]`, `["Nord"]`, `["Sud"]`, `["Centre"]` (`mô`, `răng`, `ri`, `chi`…), `["technique"]`.

### L'anglais — `en`, sur chaque sens

Le lecteur apprend souvent les trois langues : chaque sens porte aussi son
équivalent anglais, `"en": ["help", "assist"]`, du plus courant au plus rare,
un à trois. Il traduit **ce sens-là**, pas le mot en général : `avocat` donne
`lawyer` puis, plus bas, `avocado`. De l'anglais d'aujourd'hui, un verbe sans
`to`, un nom sans article, sans explication ni parenthèse. Un mot de grammaire
sans équivalent n'a pas de `en`.

## Les règles

1. **Les sens dans l'ordre de l'usage d'aujourd'hui.** Pas d'ordre historique.
   Un mot-outil peut en avoir six ; un mot rare, un ou deux. Pas de sens que
   personne n'emploie plus, sauf s'il est marqué `cổ` / `vieilli`.
2. **Un équivalent faux est pire qu'un équivalent absent.** Dans le doute, on
   n'écrit pas.
3. **Exemples : un ou deux par sens**, courts (douze mots au plus), naturels,
   d'aujourd'hui. Une phrase écrite pour l'entrée, `"source": "claude"`, qui
   n'est ni une phrase de sous-titre ni une paire Tatoeba, même retouchée. Elle
   montre la vedette dans ce sens, avec un des équivalents de la liste.
4. **La note** dit le piège que le lecteur risque : un faux ami, une
   construction, un registre, une différence avec sa langue. Sinon `""`. Pas de
   culture générale.
5. **Orthographe vietnamienne** : celle des journaux d'aujourd'hui. Le ton à
   la place moderne (`hòa`, `thủy`, `khỏe`), `y` là où ils l'écrivent (`kỹ`,
   `quý`, `lý do`).
6. **Une vedette qui n'en est pas une** — un nom propre, une erreur de
   segmentation (`ra đây`, `hiều`), un bout de locution — reçoit une ligne
   `{"word": "...", "skip": "<raison courte>"}` et rien d'autre.
7. **Pas de copie** : ni d'un dictionnaire publié, ni d'un sous-titre.
8. **Un mot de grammaire sans équivalent** — un article, `en`, `y`, `đã`, `sẽ`,
   une particule de fin de phrase — reçoit une liste vide (`"vi": []`,
   `"fr": []`) et une note qui dit comment on le rend. Jamais un équivalent
   approché (`le` → `cái`) : le lecteur le prendrait pour une traduction.
   `frvi.py check` refuse une liste vide sans note.
9. **La vedette s'écrit comme aujourd'hui.** La liste vient des sous-titres,
   qui écrivent parfois à l'ancienne (`yêu quí`, `hoà`). La graphie moderne a
   en général sa propre ligne dans la liste : l'ancienne reçoit alors
   `{"word": "yêu quí", "skip": "graphie de yêu quý"}`. Si la liste n'a que
   l'ancienne, le rédacteur écrit l'entrée sous la moderne.
10. **Pas d'exemple Tatoeba.** `frvi.py check` refuse la source `tatoeba` et
   toute paire recopiée. Une même phrase ne sert pas à plusieurs vedettes.
11. **Deux sens de même nature se distinguent.** Le premier sens d'une nature
   peut laisser `hint` (ou `sense`) vide ; un second sens de la même nature
   dit toujours ce qui le distingue. `frvi.py check` refuse le vide.
12. **Une forme fléchie n'est pas une vedette.** `cette`, `ces`, `ma`, `mes`,
   `quelle`, un féminin ou un pluriel d'adjectif : quand le mot de base a sa
   propre ligne dans `data/frvi-rank-fr.tsv`, la forme reçoit
   `{"word": "cette", "skip": "forme de ce"}`. La construction du dictionnaire
   renvoie la forme vers l'entrée du mot de base, qui nomme ses formes.

## Ce que le pilote a appris

Sur 200 entrées, les mots pleins (noms, verbes, adjectifs rares) étaient
presque tous justes. Les erreurs étaient ailleurs, et ce sont celles-ci qu'il
faut surveiller :

- **les mots de grammaire forcés** dans un équivalent : `de` + infinitif rendu
  par `để` (qui traduit *pour*), l'auxiliaire rendu par `đã`, le `il`
  impersonnel par `trời`, le `que` comparatif par `hơn`. Règle 8 ;
- **les paires Tatoeba prises sans être lues** : un côté ajoute des mots, change
  un prénom ou une date, écrit à l'ancienne (`tầu`), ou calque. Règle 10 ;
- **les notes sur les pronoms et la parenté** sans la différence Nord/Sud :
  la sœur aînée du père, le frère aîné de la mère, et la sœur aînée de la mère
  sont `bác` au Nord ; `con` pour se désigner devant un aîné est du Sud, le
  Nord dit `cháu` ; `dạ` répond, il n'appelle pas (on appelle par `anh ơi`,
  `bác ơi`). Une note de parenté dit toujours de quelle région elle parle ;
- **une explication à la place d'un équivalent** : `(thuộc) Paris`. Un
  équivalent se dit ; l'explication va dans `hint` ;
- **un faux sens par approximation** : `tiède` n'est pas `nguội` (froid),
  `cây viết` n'est pas *crayon*, `sai khiến` n'est pas *manipuler*.

## La relecture

Le relecteur reprend chaque entrée avec le même dossier, et corrige dans le
fichier : un équivalent faux ou rare, un sens qui manque parmi les plus
courants, un exemple qui sonne faux ou traduit mal, une note inutile, une
vedette qui aurait dû être `skip`. Il ne réécrit pas ce qui est juste.
