# Les histoires de « Parler » : la consigne

De courtes conversations entre animaux, pour apprendre les tournures que les
francophones emploient tous les jours et que personne n'explique : « donner un
coup de main », « s'y mettre », « tomber à l'eau ». Le lecteur est vietnamien.
Il lit une réplique à la fois, d'un geste vers le haut, comme une vidéo courte.

## Ce qui est interdit

- **Rien d'un livre.** Ni réplique, ni personnage, ni enchaînement d'une
  méthode de français, d'un film, d'une chanson. Une situation ordinaire
  (déménager, prendre un train) est à tout le monde ; sa mise en mots, non.
- Pas de recherche web. Pas de vraie personne, de marque, de politique.
- Pas de leçon de morale : personne n'explique la vie à la fin.

## Ce qui fait une bonne histoire

1. **La première réplique accroche.** On est déjà dans la situation. Pas de
   « Bonjour, comment ça va ? ».
2. **Il se passe quelque chose.** Un des deux veut une chose, un obstacle
   arrive. Une conversation où tout le monde est d'accord n'est pas une histoire.
3. **Une chute.** Un retournement, une petite bêtise, un sourire. En une réplique.
4. **On le dirait vraiment.** Du français parlé d'aujourd'hui, avec ses « on »
   et ses « ne » avalés quand ils tomberaient. Lire à voix haute.
5. **La tournure sert l'histoire.** Si on peut l'ôter sans rien perdre, elle
   est mal placée. Le contexte doit laisser deviner son sens.

## La forme

Une histoire par fichier de brouillon, `build/histoires/<id>.json` :

```json
{"id": "demenagement", "by": "claude", "added": "2026-12-23",
 "title": "Trente cartons", "vi": "Ba mươi thùng đồ", "en": "Thirty boxes",
 "topic": "demander de l'aide", "place": "roofs", "cast": ["fox", "bear"],
 "lines": [
  {"who": 0, "fr": "Samedi, je déménage. Tu me donnes un coup de main ?",
   "vi": "Thứ Bảy tớ chuyển nhà. Cậu giúp tớ một tay nhé?", "en": "I'm moving on Saturday. Can you give me a hand?",
   "marks": [{"text": "donnes un coup de main", "phrase": "donner un coup de main"}]}],
 "phrases": [
  {"fr": "donner un coup de main", "vi": ["giúp một tay"], "en": ["give a hand"], "register": "thân mật",
   "note": "", "example": {"fr": "Mon frère m'a donné un coup de main hier.", "vi": "Hôm qua anh tôi giúp tôi một tay."}}]}
```

- **6 à 10 répliques**, 14 mots français au plus chacune, deux personnages.
- **3 ou 4 tournures**, chacune marquée dans une réplique. `marks.text` reprend
  les mots exacts de la réplique ; `phrase` est la forme du dictionnaire.
- `vi` et `en` traduisent le **sens** de la réplique, comme un ami la dirait,
  pas mot à mot. Les animaux se tutoient : « tớ / cậu » en vietnamien.
- `register` : `thân mật`, `thông tục`, `trang trọng`, ou `""`.
- `note`, en vietnamien, dit le piège ou l'image de la tournure. Sinon `""`.
- L'exemple est une autre situation que l'histoire, 12 mots au plus.
- Une tournure ne sert qu'à une histoire.
- `cast` et `place` : seulement ce que l'app sait dessiner. La liste est dans
  `scripts/histoires.py`.

## Le plan

`data/histoires-plan.tsv` donne à chaque histoire sa situation, ses deux animaux
et une tournure imposée. Les deux tournures réservées sont une proposition : on
les prend si elles viennent toutes seules, sinon on en choisit d'autres. Une
tournure réservée à une autre histoire est interdite ; `verifier` le dit.
