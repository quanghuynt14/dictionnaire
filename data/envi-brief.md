# Anh–Việt : la consigne de rédaction

Ce que lit chaque rédacteur et chaque relecteur. Le dictionnaire ne contient
que ces entrées. Lecteur : un Vietnamien qui apprend l'anglais, et souvent
le français.

## Ce qu'on n'utilise pas

**Aucun Wiktionnaire**, aucun autre dictionnaire, aucune recherche web, aucun
sous-titre, aucune phrase de Tatoeba. On écrit avec ce qu'on sait des langues.

## Le format d'un lot

Texte brut. `python3 scripts/envi.py verifier <fichier>` le contrôle.

```
# miss
- Động từ | nhớ | thấy thiếu vắng ai, điều gì | manquer à
> I miss my family. = Tôi nhớ gia đình.
! Người được nhớ là tân ngữ: « I miss you » = « Tôi nhớ bạn ».
- Động từ | lỡ, nhỡ | không kịp | rater, manquer
> We missed the last bus. = Chúng tôi lỡ chuyến xe buýt cuối.
- Danh từ [trang trọng] | cô | trước họ của phụ nữ chưa chồng | mademoiselle
> Miss Brown teaches music. = Cô Brown dạy nhạc.

# days ~ dạng của day
```

- `# mot` : la vedette de la liste, dans l'ordre de la liste (majuscules : règle 10).
- `- nature [registre] | équivalents vietnamiens | précision | équivalents français`
- `> anglais = vietnamien` : un ou deux exemples par sens.
- `! note` : facultative, une seule par sens.
- `# mot ~ raison` : un mot qui n'aura pas d'entrée. `dạng của X` pour une forme
  fléchie, `cách viết khác của X`, `viết tắt của X`, `lỗi chính tả của X`
  (X a son entrée), `tên riêng`, `không phải từ`.

Natures : Danh từ, Động từ, Trợ động từ, Tính từ, Phó từ, Đại từ, Giới từ, Liên từ,
Thán từ, Mạo từ, Từ hạn định, Số từ, Cụm từ.
Registres : thân mật, thông tục, trang trọng, cổ, chuyên ngành, xúc phạm.

## Les règles

1. **Le sens le plus courant aujourd'hui d'abord.** Un mot-outil peut avoir six
   sens, un verbe très courant huit, un mot rare un ou deux. Pas de sens que
   personne n'emploie plus.
2. **Un équivalent faux est pire qu'un équivalent absent.** Dans le doute, rien.
3. **Équivalents vietnamiens** : un à quatre, du plus courant au plus rare, ce
   qu'on dit et écrit aujourd'hui. Pas d'explication dedans : elle va dans la
   précision. Un mot de grammaire sans équivalent laisse la case vide et a une
   note qui dit comment on le rend (`the`, `do` de question).
4. **Équivalents français** : un à trois, pour ce sens-là. Un verbe à
   l'infinitif, un nom sans article. Case vide s'il n'y en a pas.
5. **Précision** : obligatoire pour le deuxième sens d'une même nature, vide
   quand elle n'apporte rien. En vietnamien.
6. **Exemples** : douze mots anglais au plus, naturels, d'aujourd'hui, écrits
   pour l'entrée. Ils montrent la vedette (ou une de ses formes) dans ce sens,
   et la traduction emploie un des équivalents. Pas deux fois la même phrase.
   Dehors les gabarits : pas de « Tom », pas dix phrases sur le temps qu'il fait.
7. **Note** : le piège que rencontre un Vietnamien. Faux synonyme (`say` /
   `tell`), préposition (`listen to`), nom indénombrable (`advice`), pluriel ou
   passé irrégulier, prononciation muette, différence avec le français
   (`library` n'est pas `librairie`). En vietnamien, une ou deux phrases. Pas de
   note quand il n'y a pas de piège.
8. **Verbes à particule et expressions très courants** : un sens `Cụm từ`, dont
   la précision commence par l'expression : `- Cụm từ | bỏ cuộc | give up |
   abandonner`. Trois au plus par mot.
9. **Forme ou mot ?** Une forme fléchie sans vie propre est un renvoi
   (`days ~ dạng của day`). Une forme qui est aussi un mot courant a une entrée,
   avec ses sens à elle seulement (`left` : bên trái ; `better`, `used to`,
   `interesting`), et sa note dit de quoi elle est la forme.
10. **Noms propres** : prénoms et noms de famille sont `~ tên riêng`. Les pays, langues,
    peuples, villes connues, jours et mois ont une entrée.
    Un mot courant qui est aussi un prénom garde son entrée (`rose`, `mark`).
    Un nom surtout connu comme nom de famille (`miller`) est `~ tên riêng`.
    **Majuscules** : la liste est en minuscules ; la vedette, elle, s'écrit comme
    en anglais (`# Russia`, `# Wednesday`, `# Jewish`, `# I`). La note ne le répète pas.
11. **Mots grossiers** : une entrée exacte, avec son registre, et un équivalent
    du même niveau. Une insulte contre un groupe porte `[xúc phạm]` et une note.
    La note dit que c'est une insulte ; l'exemple rapporte ou condamne le mot, il ne
    l'emploie pas.
12. **Anglais américain** d'abord ; la forme britannique dans la note.
13. **Orthographe vietnamienne** d'aujourd'hui : `hòa`, `thủy`, `khỏe`, `kỹ`, `quý`.
    « Tôi / bạn / anh / chị / nó » selon la scène, pas toujours « bạn ».

14. **Pas d'absolu gratuit dans une note** : « luôn », « chỉ », « không bao giờ »,
    « người Mỹ không nói » étaient faux deux fois dans le premier lot. On écrit
    « thường », ou rien.
15. **Relire chaque phrase vietnamienne sans l'anglais.** Si elle sent la
    traduction (« dành cho tôi một cái vỗ »), on la redit comme on parle.
16. **Le plafond de huit sens compte les `Cụm từ`.** Une case vietnamienne vide
    est permise quand le mot disparaît d'ordinaire dans la traduction, avec une note.
17. **Le premier équivalent, lu seul, doit désigner la bonne chose** : `chips`
    n'est pas « khoai tây chiên » (des frites). Dans les exemples, pas de
    « một sự + động từ ».
18. **L'équivalent a la même nature que le sens** : `extreme`, adjectif, n'est pas
    « cực kỳ ». Un nom d'action (`hit`, `shove`, `squeeze`) se rend en général par
    un verbe dans l'exemple, pas par « cho … một cú … ».
19. **Pronoms et réponses** : ne pas calquer « it », « them », « for » (« thử chúng
    đi », « Bạn muốn gì cho sinh nhật? ») : le vietnamien les omet ou redit le nom.
    « có … không? » se répond « có », « … chưa? » se répond « rồi ».
20. **« never » au passé** se rend par « chưa từng », « mãi không », pas « không
    bao giờ ». Un adjectif composé prend son trait d'union (`ten-dollar bill`).
    Un sens de nom n'a pas un adjectif ou un verbe nu pour équivalent, sauf quand le
    vietnamien ne dit pas autrement (« chảy máu »).
21. **Registre et équivalent vont ensemble**, en vietnamien comme en français : pas
    de mot neutre sous `[thông tục]`. Les mots les plus crus (`địt`, `đụ`, `lồn`)
    ne servent que dans l'entrée du mot anglais qui les veut dire, jamais comme
    simple renforcement (`fucking` : « vãi », pas « vãi lồn »).
22. **L'expression qui est l'emploi principal passe en premier** (`at least` pour
    `least`). Une expression surtout négative se donne au négatif (`not give a damn`).
23. **L'exemple montre la nature et la construction du sens** (`around` adverbe
    n'a pas un exemple où il est préposition).
24. **Chaque équivalent, pas seulement le premier**, a la même étendue et la même
    force que le mot : `chuckle` n'est pas « cười khúc khích » (`giggle`), `cop`
    n'est pas d'abord « cớm ». Un sigle courant de même graphie (`MA` pour `ma`)
    peut être un sens, avec ses majuscules dans la précision.
25. **Les couleurs se précisent** : `green` est « xanh lá », `blue` « xanh dương »,
    jamais « xanh » tout seul, sauf quand la chose le dit (« trời xanh »).
26. **Une note qui interdit une construction** (« không phải X with ») : seulement
    si elle est vraiment fautive partout. Et la note ne contredit pas l'exemple.
27. **Un sens, une idée.** Si la précision relie deux idées par « ; », ce sont deux
    sens, ou l'équivalent doit convenir aux deux. Une note sur un faux ami français
    dit aussi ce que le mot français veut dire.
28. **Un équivalent ne vaut pas que dans une seule expression** : « ngoại ngữ » n'est
    pas `language`, « hôm sau » n'est pas `following`. Et une note vaut pour toute
    l'entrée : elle ne contredit pas un autre sens.
29. **La note se place sous le sens dont elle parle.** Un équivalent vient du mot,
    pas du contexte de l'exemple (`perfectly` n'est pas « rất vừa »).
30. **Les degrés de probabilité restent justes** : `certainly` chắc chắn, `likely`
    nhiều khả năng, `probably` chắc là, `maybe` có lẽ, `possible` có thể. Même soin
    pour la cause et l'effet : `exciting` n'est pas `excited`.
31. **Lire chaque équivalent seul** : un bout d'expression est faux tout seul
    (« lắp » pour « lắp đạn »). Avant d'écrire `~ dạng của X`, penser aux
    expressions propres à la forme (`tied game`, `get laid`) : si elle en a de
    courantes, elle a une entrée.
32. **« X gives her an edge »** ne se calque pas (« X cho cô ấy lợi thế ») : on dit
    « Nhờ X, cô ấy có lợi thế ».
33. **« X của anh ấy là + tính từ »** est presque toujours un calque (« Ý định của anh
    ấy là tốt ») : on dit « Anh ấy có ý tốt ». Janvier est « tháng Một », pas
    « tháng Giêng », qui est du calendrier lunaire.
34. **Le mot juste de la scène** : on « chia bài », on ne « đưa » pas les cartes. Si
    l'équivalent courant ne va pas dans la scène, on change de scène ou on ajoute
    l'équivalent qui va.
35. **Deux équivalents sûrs valent mieux que trois.** Le dernier de la liste est
    souvent celui qui est faux ou qui remplit : on l'enlève au moindre doute.
    Un deuxième qui ne fait qu'allonger le premier (« có ảnh hưởng, có ảnh hưởng
    lớn ») n'apporte rien : on l'enlève aussi.
36. **Le registre va entre crochets**, jamais dans la précision, et ne s'oublie pas
    sur les expressions (`no sweat`). Un verbe à particule est un `Cụm từ`.
37. **Argot dont l'équivalent familier trompe tout seul** (`weed` : « cỏ ») : le mot
    clair d'abord, le mot familier ensuite (« cần sa, cỏ »). La règle 17 l'emporte
    alors sur la 21.
38. **Un nom d'action ou d'état garde « việc », « sự » ou « buổi »** (`storage` : « việc lưu trữ »,
    pas « lưu trữ »). Une note « Khác tiếng Pháp X » ne contredit pas la case
    française : si elle donne X, la note est à revoir.
    La forme nominale seule, pas les deux : « sự vô tội », sans « vô tội » devant.
39. **Le verbe vietnamien prend-il le même objet ?** `avenge` quelqu'un est « trả thù
    cho » : « trả thù » seul viserait l'ennemi. On vérifie avec l'exemple.
40. **Le mot d'aujourd'hui avant le vieil emprunt français** : « đàn violin » avant
    « vĩ cầm », « container » avant « công-ten-nơ », « quần short » avant « quần soóc ».
41. **Les calques des petits mots** : `for dinner` n'est pas « cho bữa tối » mais « ăn
    tối » ; `with a creak` n'est pas « với một tiếng » ; `have a…` n'est pas « có một… ».
    Pas de « nhận được sự… » ni de « cần có sự… » dans un exemple : un verbe suffit.
    `by Friday` est « chậm nhất là thứ Sáu », pas « trước thứ Sáu ».
42. **Une note d'orthographe ne compte pas les lettres**, elle montre les groupes :
    `successfully` a « cc », « ss », « ll ».
43. **Les règles 24, 35 et 39 valent aussi pour la case française** : même force, même
    objet (`wail` n'est pas « gémir »).
44. **Les planètes** s'écrivent « Sao Hỏa », « Sao Kim », « Trái Đất » : deux majuscules.
45. **La note et l'équivalent disent la même chose** : si la note distingue X de Y
    (`mist` et `fog`), l'équivalent de X ne peut pas être le mot de Y (« sương mù »).
46. **Lire l'équivalent seul, comme un Vietnamien d'aujourd'hui** : a-t-il un autre sens
    plus courant ? « thuê bao » est un abonnement de téléphone, pas un avion affrété ;
    « cái kéo » est une paire de ciseaux.
47. **Avant de renvoyer une forme en -ing ou -ed**, se demander si c'est aussi un adjectif
    courant (`grieving`, `crippled`) ou un nom courant (`vomiting`) : alors, une entrée.
48. **Relire la phrase vietnamienne pour les coupures trompeuses** : « hai lọ nhỏ máu »
    se lit « nhỏ máu » (saigner goutte à goutte). On change de mot ou d'ordre.
49. **Christianisme : « Kitô giáo »** ; catholique : « Công giáo ». « Cơ Đốc giáo »
    seulement en deuxième équivalent de `Christian` et `Christianity`. Pas « đạo Thiên Chúa ».
50. **Une note qui ne fait que répéter l'exemple** est à enlever.
51. **L'exemple ne contredit pas la note** de sa propre entrée (région, usage, emploi).
52. **Une contraction** (`don't`, `she'd`) a une entrée : un sens par forme pleine
    (« she would », « she had »), l'équivalent vietnamien le plus simple, et une note qui
    donne la forme pleine. Une variante d'orthographe (`chilli`) renvoie à l'entrée.
53. **« không chỉ » est ambigu dans une note** (« pas seulement » ou « ne désigne pas ») :
    écrire « không có nghĩa là ». Et « tiểu sử của X » se lit « écrite par X » : « về X ».
54. **Un mot de l'écrit se traduit par une phrase qu'un journal vietnamien écrirait.** Le nom
    abstrait anglais devient un verbe (`the acquisition of…` : « mua lại… »), pas « việc… của… ».
55. **Un mot qui ressemble au français : vérifier s'il est un faux ami** (`tract`, `partition`,
    `honorary`), et le dire en note. Pas la paire « sự X, việc X » (règle 35).
56. **« London »**, pas « Luân Đôn », dans les exemples. Et avant de donner à un singulier le sens
    de son pluriel (`premise` / `premises`), voir si le pluriel a déjà son entrée.
57. **Les faits d'un exemple sont vrais** (dates, histoire, sciences), ou l'exemple n'en
    affirme pas. Un étage se dit « tầng mười một », sans « thứ ».
58. **Le terme exact, pas le voisin** : `secretion` est « sự tiết », pas « sự bài tiết » ;
    `carbohydrate` n'est pas « tinh bột ». Un poste de joueur dit son sport (`linebacker`).
59. **Trois pièges de lecture** : « nghi ngờ » suivi d'une phrase se lit « soupçonner que » : pour
    `doubt that`, écrire « không tin rằng ». « sau khi sinh » se lit aussi « après avoir
    accouché » : « khi mới chào đời ». « cứu cánh » n'est pas un secours, c'est un but.

## La relecture

Le relecteur lit toute la liste et tout le lot, et corrige dans le fichier : un
équivalent faux ou vieilli, un sens courant oublié, un ordre qui n'est pas celui
d'aujourd'hui, un exemple qui sonne faux ou mal traduit, une note fausse ou
inutile, une vedette mal renvoyée. Il ne réécrit pas ce qui est juste.
