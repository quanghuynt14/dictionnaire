#!/usr/bin/env python3
"""La prononciation des vedettes françaises, tirée de la colonne `syll` de Lexique.

Lexique écrit en SAMPA à lui (« k§-t@ »). On le ramène à l'API, et on corrige
en chemin ce qu'une comparaison avec l'orthographe des 9 700 vedettes a montré :

- toute syllabe ouverte y prend « o » (comment = « ko-m@ »). Les dictionnaires
  écrivent /kɔmɑ̃/ : un `o` simple s'ouvre, sauf devant /z/ ou une voyelle, en
  fin de mot et dans -otion. `ô`, `au`, `eau` restent fermés ;
- quelques syllabes fermées gardent « e » ou « o » (destin, observer) ;
- une poignée d'erreurs et d'emprunts, dans BY_HAND.

Les syllabes ne sont pas marquées : la coupe de Lexique est souvent fausse
(« dep-lwa-je », « Ek-sfam »).
"""

import collections
import csv
import re

import sources as S
from lexique import open_lexique

API = {"R": "ʁ", "O": "ɔ", "E": "ɛ", "°": "ə", "2": "ø", "9": "œ", "5": "ɛ̃", "1": "œ̃",
       "@": "ɑ̃", "§": "ɔ̃", "8": "ɥ", "S": "ʃ", "Z": "ʒ", "N": "ɲ", "G": "ŋ", "g": "ɡ"}

# La catégorie d'un sens -> celles de Lexique : « président » est un nom, pas
# la forme de présider ; « supporter » est les deux, et se dit de deux façons.
POS = {"Danh từ": ("NOM",), "Động từ": ("VER", "AUX"), "Tính từ": ("ADJ",),
       "Phó từ": ("ADV",), "Thán từ": ("ONO",)}

BY_HAND = {
    "plus": ["ply", "plys"],
    # Absents de Lexique.
    # 31 déc. : les locutions de fr-046 et fr-047.
    "participer à": ["paʁtisipe a"], "renoncer à": ["ʁənɔ̃se a"], "plus tard": ["ply taʁ"],
    "plus loin": ["ply lwɛ̃"], "penser à": ["pɑ̃se a"], "échapper à": ["eʃape a"],
    "sans importance": ["sɑ̃ zɛ̃pɔʁtɑ̃s"], "prêter attention à": ["pʁɛte atɑ̃sjɔ̃ a"],
    "veiller à": ["veje a"], "transformer en": ["tʁɑ̃sfɔʁme ɑ̃"], "c'est pour ça que": ["sɛ puʁ sa kə"],
    "qu'est-ce qu'il y a": ["kɛs kil ja"], "avoir des ennuis": ["avwaʁ de zɑ̃nɥi"],
    "assister à": ["asiste a"], "tourner en dérision": ["tuʁne ɑ̃ deʁizjɔ̃"],
    "passer en revue": ["pase ɑ̃ ʁəvy"], "en arrière": ["ɑ̃ naʁjɛʁ"], "non plus": ["nɔ̃ ply"],
    "rester en contact": ["ʁɛste ɑ̃ kɔ̃takt"], "adhérer à": ["adeʁe a"], "échouer à": ["eʃwe a"],
    "faire penser à": ["fɛʁ pɑ̃se a"], "plus tôt": ["ply to"], "flambant neuf": ["flɑ̃bɑ̃ nœf"],
    "de tous les jours": ["də tu le ʒuʁ"], "vendre aux enchères": ["vɑ̃dʁ o zɑ̃ʃɛʁ"],
    "remettre à plus tard": ["ʁəmɛtʁ a ply taʁ"], "passer au peigne fin": ["pase o pɛɲ fɛ̃"],
    "mettre en évidence": ["mɛtʁ ɑ̃ nevidɑ̃s"], "de premier ordre": ["də pʁəmjɛ ʁɔʁdʁ"],
    "poser un lapin à": ["poze œ̃ lapɛ̃ a"], "fermer les yeux sur": ["fɛʁme le zjø syʁ"],
    "faire des efforts": ["fɛʁ de zefɔʁ"], "porter atteinte à": ["pɔʁte atɛ̃t a"],
    "aux anges": ["o zɑ̃ʒ"], "sans effort": ["sɑ̃ zefɔʁ"], "bien élevé": ["bjɛ̃ nelve"],
    "et alors": ["e alɔʁ"], "songer à": ["sɔ̃ʒe a"], "chercher à tâtons": ["ʃɛʁʃe a tatɔ̃"],
    "faire des heures supplémentaires": ["fɛʁ de zœʁ syplemɑ̃tɛʁ"], "c'est vrai": ["sɛ vʁɛ"],
    "ce n'est rien": ["sə nɛ ʁjɛ̃"], "tirer au sort": ["tiʁe o sɔʁ"], "vas-y": ["vazi"],
    "SMS": ["ɛsɛmɛs"], "BD": ["bede"], "oups": ["ups"], "démo": ["demo"],
    # 31 déc. : les locutions de fr-050 et fr-052.
    "en outre": ["ɑ̃ nutʁ"], "moins de": ["mwɛ̃ də"], "encore et encore": ["ɑ̃kɔʁ e ɑ̃kɔʁ"],
    "manger au restaurant": ["mɑ̃ʒe o ʁɛstɔʁɑ̃"], "jeter un œil à": ["ʒəte œ̃ nœj a"],
    "en échange": ["ɑ̃ neʃɑ̃ʒ"], "passer un savon à": ["pase œ̃ savɔ̃ a"],
    "avoir un rapport avec": ["avwaʁ œ̃ ʁapɔʁ avɛk"], "céder à": ["sede a"],
    "voler en éclats": ["vɔle ɑ̃ nekla"], "retourner à": ["ʁətuʁne a"], "de bas étage": ["də ba zetaʒ"],
    "coller à": ["kɔle a"], "qu'est-ce que": ["kɛs kə"], "pousser à": ["puse a"],
    "jeter un sort": ["ʒəte œ̃ sɔʁ"], "il y a un instant": ["il ja œ̃ nɛ̃stɑ̃"], "c'est sûr": ["sɛ syʁ"],
    "inviter à sortir": ["ɛ̃vite a sɔʁtiʁ"], "tous les deux": ["tu le dø"],
    "en état de marche": ["ɑ̃ neta də maʁʃ"], "deux ou trois": ["dø zu tʁwa"], "plus mal": ["ply mal"],
    "donner un coup de pied": ["dɔne œ̃ ku də pje"], "en or": ["ɑ̃ nɔʁ"],
    "garder à l'esprit": ["ɡaʁde a lɛspʁi"], "accéder à": ["aksede a"],
    "entrer en vigueur": ["ɑ̃tʁe ɑ̃ viɡœʁ"], "être en plein essor": ["ɛtʁ ɑ̃ plɛ nesɔʁ"],
    "viser à": ["vize a"], "couler à flots": ["kule a flo"], "succéder à": ["syksede a"],
    "annuler un rendez-vous": ["anyle œ̃ ʁɑ̃devu"],
    # 31 déc. : les locutions de fr-054.
    "plein aux as": ["plɛ̃ o zas"], "éclater en sanglots": ["eklate ɑ̃ sɑ̃ɡlo"], "ex": ["ɛks"],
    "sans engagement": ["sɑ̃ zɑ̃ɡaʒmɑ̃"], "en activité": ["ɑ̃ naktivite"],
    "faire des histoires": ["fɛʁ de zistwaʁ"], "couper en tranches": ["kupe ɑ̃ tʁɑ̃ʃ"],
    "laisser entendre": ["lese ɑ̃tɑ̃dʁ"], "sans espoir": ["sɑ̃ zɛspwaʁ"],
    "passer au crible": ["pase o kʁibl"], "sans hésiter": ["sɑ̃ zezite"],
    "envoyer un message": ["ɑ̃vwaje œ̃ mesaʒ"], "dans une certaine mesure": ["dɑ̃ zyn sɛʁtɛn məzyʁ"],
    "passer au micro-ondes": ["pase o mikʁoɔ̃d"], "sauter en parachute": ["sote ɑ̃ paʁaʃyt"],
    "lit à barreaux": ["li a baʁo"], "en attente": ["ɑ̃ natɑ̃t"], "K.-O.": ["kao"],
    "faire le buzz": ["fɛʁ lə bœz"],
    # 31 déc. : les locutions de fr-055.
    "à sens unique": ["a sɑ̃s ynik"], "fouler aux pieds": ["fule o pje"],
    "en aucun cas": ["ɑ̃ nokœ̃ ka"], "écouter aux portes": ["ekute o pɔʁt"],
    "mettre en accusation": ["mɛtʁ ɑ̃ nakyzasjɔ̃"], "complément alimentaire": ["kɔ̃plemɑ̃ alimɑ̃tɛʁ"],
    "sujet à": ["syʒɛ a"], "en aval": ["ɑ̃ naval"], "panier à linge": ["panje a lɛ̃ʒ"],
    "eaux usées": ["o zyze"], "jouxter": ["ʒukste"], "laisser échapper": ["lese eʃape"],
    "date de péremption": ["dat də peʁɑ̃psjɔ̃"], "téléviser": ["televize"],
    # 31 déc. : les locutions de fr-057 et fr-058.
    "ne pas en revenir": ["nə pa ɑ̃ ʁəvniʁ"], "remonter à": ["ʁəmɔ̃te a"],
    "sans emploi": ["sɑ̃ zɑ̃plwa"], "en plein essor": ["ɑ̃ plɛ nesɔʁ"],
    "nouilles instantanées": ["nuj ɛ̃stɑ̃tane"], "pour ce qui est de": ["puʁ sə ki ɛ də"],
    "avoir un enfant": ["avwaʁ œ̃ nɑ̃fɑ̃"], "éclater au grand jour": ["eklate o ɡʁɑ̃ ʒuʁ"],
    "repenser à": ["ʁəpɑ̃se a"], "grand ouvert": ["ɡʁɑ̃ tuvɛʁ"], "laisser entrer": ["lese ɑ̃tʁe"],
    "ça m'est égal": ["sa mɛ teɡal"], "c'est bon": ["sɛ bɔ̃"],
    "en un rien de temps": ["ɑ̃ nœ̃ ʁjɛ̃ də tɑ̃"], "courrier indésirable": ["kuʁje ɛ̃deziʁabl"],
    "pas à sa place": ["pa a sa plas"], "billet aller-retour": ["bijɛ aleʁətuʁ"],
    "purger une peine": ["pyʁʒe yn pɛn"], "pousser un cri": ["puse œ̃ kʁi"],
    "sans encombre": ["sɑ̃ zɑ̃kɔ̃bʁ"], "toucher à": ["tuʃe a"], "blender": ["blɛndœʁ"],
    "snowboard": ["snobɔʁd"], "Têt": ["tɛt"], "diffuser en direct": ["difyze ɑ̃ diʁɛkt"],
    "frères et sœurs": ["fʁɛʁ e sœʁ"], "jouer un sale tour": ["ʒwe œ̃ sal tuʁ"],
    "en haut de": ["ɑ̃ o də"], "pas le moins du monde": ["pa lə mwɛ̃ dy mɔ̃d"],
    "ne pas hésiter à": ["nə pa ezite a"], "passer à tabac": ["pase a taba"],
    "tomber en morceaux": ["tɔ̃be ɑ̃ mɔʁso"], "fermer à clé": ["fɛʁme a kle"],
    "il était une fois": ["il etɛ tyn fwa"], "lever les yeux au ciel": ["ləve le zjø o sjɛl"],
    "voix off": ["vwa ɔf"], "Occident": ["ɔksidɑ̃"], "quand on parle du loup": ["kɑ̃ tɔ̃ paʁl dy lu"],
    # 31 déc. : les locutions de fr-059 et fr-060.
    "bien immobilier": ["bjɛ̃ nimɔbilje"], "Amérindien": ["ameʁɛ̃djɛ̃"],
    "traîner en longueur": ["tʁene ɑ̃ lɔ̃ɡœʁ"], "pas dans son assiette": ["pa dɑ̃ sɔ̃ nasjɛt"],
    "exploitation agricole": ["ɛksplwatasjɔ̃ aɡʁikɔl"], "tourner autour de": ["tuʁne otuʁ də"],
    "demander en mariage": ["dəmɑ̃de ɑ̃ maʁjaʒ"], "pour cent": ["puʁ sɑ̃"],
    "faire son coming out": ["fɛʁ sɔ̃ kɔmiŋ awt"], "tirer à pile ou face": ["tiʁe a pil u fas"],
    "avoir un accident": ["avwaʁ œ̃ naksidɑ̃"], "donner un exemple": ["dɔne œ̃ nɛɡzɑ̃pl"],
    "donner à manger": ["dɔne a mɑ̃ʒe"], "passer un appel": ["pase œ̃ napɛl"],
    "laisser un message": ["lese œ̃ mesaʒ"], "laisser un pourboire": ["lese œ̃ puʁbwaʁ"],
    "rater son examen": ["ʁate sɔ̃ nɛɡzamɛ̃"], "réussir son examen": ["ʁeysiʁ sɔ̃ nɛɡzamɛ̃"],
    "attraper un rhume": ["atʁape œ̃ ʁym"], "arriver à l'heure": ["aʁive a lœʁ"],
    "arriver en retard": ["aʁive ɑ̃ ʁətaʁ"], "quitter son emploi": ["kite sɔ̃ nɑ̃plwa"],
    "signer un contrat": ["siɲe œ̃ kɔ̃tʁa"], "rembourser un prêt": ["ʁɑ̃buʁse œ̃ pʁɛ"],
    "payer en espèces": ["peje ɑ̃ nɛspɛs"], "raconter des histoires": ["ʁakɔ̃te de zistwaʁ"],
    "parler affaires": ["paʁle afɛʁ"], "rester au lit": ["ʁɛste o li"],
    "rester à la maison": ["ʁɛste a la mɛzɔ̃"], "aller au lit": ["ale o li"],
    "aller à l'école": ["ale a lekɔl"], "appeler à l'aide": ["aple a lɛd"],
    "changer une couche": ["ʃɑ̃ʒe yn kuʃ"],
    # 1er janv. 2027 : les locutions et les mots de fr-061 à fr-081.
    "à bon entendeur": ["a bɔ̃ nɑ̃tɑ̃dœʁ"], "à bras ouverts": ["a bʁa zuvɛʁ"],
    "à cor et à cri": ["a kɔʁ e a kʁi"], "à main armée": ["a mɛ̃ naʁme"],
    "à part entière": ["a paʁ ɑ̃tjɛʁ"], "acheter en ligne": ["aʃte ɑ̃ liɲ"],
    "aller à la pêche": ["ale a la pɛʃ"], "aller aux toilettes": ["ale o twalɛt"],
    "appel en absence": ["apɛl ɑ̃ napsɑ̃s"], "appli de rencontre": ["apli də ʁɑ̃kɔ̃tʁ"],
    "arriver à point nommé": ["aʁive a pwɛ̃ nɔme"], "au plus vite": ["o ply vit"],
    "au premier abord": ["o pʁəmjɛ ʁabɔʁ"], "aux alentours de": ["o zalɑ̃tuʁ də"],
    "aux petits oignons": ["o pəti zɔɲɔ̃"],
    "avoir d'autres chats à fouetter": ["avwaʁ dotʁ ʃa a fwete"],
    "avoir la tête sur les épaules": ["avwaʁ la tɛt syʁ le zepol"],
    "avoir les yeux plus gros que le ventre": ["avwaʁ le zjø ply ɡʁo kə lə vɑ̃tʁ"],
    "bien à vous": ["bjɛ̃ na vu"], "brûler les étapes": ["bʁyle le zetap"],
    "brûler un feu rouge": ["bʁyle œ̃ fø ʁuʒ"], "c'est la vie": ["sɛ la vi"],
    "c'est le bouquet": ["sɛ lə bukɛ"], "casser les oreilles": ["kase le zɔʁɛj"],
    "coloc": ["kɔlɔk"], "commander en ligne": ["kɔmɑ̃de ɑ̃ liɲ"],
    "de but en blanc": ["də byt ɑ̃ blɑ̃"], "de fil en aiguille": ["də fil ɑ̃ neɡɥij"],
    "de fond en comble": ["də fɔ̃ tɑ̃ kɔ̃bl"], "dos à dos": ["do a do"],
    "en avoir plein le dos": ["ɑ̃ navwaʁ plɛ̃ lə do"],
    "en faire tout un plat": ["ɑ̃ fɛʁ tu tœ̃ pla"], "faire ses adieux": ["fɛʁ se zadjø"],
    "faire un effort": ["fɛʁ œ̃ nefɔʁ"], "faire un pas en avant": ["fɛʁ œ̃ pa ɑ̃ navɑ̃"],
    "goût amer": ["ɡu amɛʁ"], "grand écran": ["ɡʁɑ̃ tekʁɑ̃"],
    "guichet automatique": ["ɡiʃɛ otɔmatik"], "heureux événement": ["øʁø zevɛnmɑ̃"],
    "infection urinaire": ["ɛ̃fɛksjɔ̃ yʁinɛʁ"], "jeter un froid": ["ʒəte œ̃ fʁwa"],
    "jouer avec le feu": ["ʒwe avɛk lə fø"], "jouer un tour": ["ʒwe œ̃ tuʁ"],
    "laisser à désirer": ["lese a deziʁe"], "livraison à domicile": ["livʁɛzɔ̃ a dɔmisil"],
    "marcher sur des œufs": ["maʁʃe syʁ de zø"], "mener à bien": ["məne a bjɛ̃"],
    "mentir comme un arracheur de dents": ["mɑ̃tiʁ kɔm œ̃ naʁaʃœʁ də dɑ̃"],
    "mettre en avant": ["mɛtʁ ɑ̃ navɑ̃"], "mettre les points sur les i": ["mɛtʁ le pwɛ̃ syʁ le zi"],
    "moins cher": ["mwɛ̃ ʃɛʁ"], "monter en grade": ["mɔ̃te ɑ̃ ɡʁad"],
    "ne pas avoir froid aux yeux": ["nə pa avwaʁ fʁwa o zjø"],
    "ne pas avoir la langue dans sa poche": ["nə pa avwaʁ la lɑ̃ɡ dɑ̃ sa pɔʃ"],
    "ne pas être dans son assiette": ["nə pa ɛtʁ dɑ̃ sɔ̃ nasjɛt"],
    "ne pas être sorti de l'auberge": ["nə pa ɛtʁ sɔʁti də lobɛʁʒ"],
    "parler à cœur ouvert": ["paʁle a kœʁ uvɛʁ"], "pas un chat": ["pa zœ̃ ʃa"],
    "passer à côté de": ["pase a kote də"], "passer à la caisse": ["pase a la kɛs"],
    "passer à table": ["pase a tabl"], "pied-à-terre": ["pje a tɛʁ"], "plus rien": ["ply ʁjɛ̃"],
    "poudre aux yeux": ["pudʁ o zjø"], "pousser à bout": ["puse a bu"],
    "premier amour": ["pʁəmjɛ ʁamuʁ"], "prendre en otage": ["pʁɑ̃dʁ ɑ̃ nɔtaʒ"],
    "prendre ses aises": ["pʁɑ̃dʁ se zɛz"],
    "prendre ses jambes à son cou": ["pʁɑ̃dʁ se ʒɑ̃b a sɔ̃ ku"],
    "prendre son envol": ["pʁɑ̃dʁ sɔ̃ nɑ̃vɔl"], "repos hebdomadaire": ["ʁəpo ɛbdɔmadɛʁ"],
    "retomber en enfance": ["ʁətɔ̃be ɑ̃ nɑ̃fɑ̃s"], "rien à faire": ["ʁjɛ̃ na fɛʁ"],
    "rien à voir": ["ʁjɛ̃ na vwaʁ"], "rouler à toute allure": ["ʁule a tut alyʁ"],
    "sans issue": ["sɑ̃ zisy"], "sans plus attendre": ["sɑ̃ ply zatɑ̃dʁ"],
    "sauter un repas": ["sote œ̃ ʁəpa"], "se faire des idées": ["sə fɛʁ de zide"],
    "se jeter à l'eau": ["sə ʒəte a lo"], "soulever un lièvre": ["sulve œ̃ ljɛvʁ"],
    "talon d'Achille": ["talɔ̃ daʃil"], "tirer un trait sur": ["tiʁe œ̃ tʁɛ syʁ"],
    "tourner un film": ["tuʁne œ̃ film"], "tous les trente-six du mois": ["tu le tʁɑ̃tsis dy mwa"],
    "tout en bas": ["tu tɑ̃ ba"], "tout est bien qui finit bien": ["tu tɛ bjɛ̃ ki fini bjɛ̃"],
    "travailler au noir": ["tʁavaje o nwaʁ"], "qu'est-ce qui se passe": ["kɛs ki sə pas"],
    "jouer un rôle": ["ʒwe œ̃ ʁol"], "quand il s'agit de": ["kɑ̃ til saʒi də"],
    "aller droit au but": ["ale dʁwa o byt"], "passer une nuit blanche": ["pase yn nɥi blɑ̃ʃ"],
    "sans effet": ["sɑ̃ zefɛ"], "sans alcool": ["sɑ̃ zalkɔl"],
    "réserver une table": ["ʁezɛʁve yn tabl"], "gagner au loto": ["ɡaɲe o lɔto"],
    "en haillons": ["ɑ̃ ajɔ̃"], "prendre de grands airs": ["pʁɑ̃dʁ də ɡʁɑ̃ zɛʁ"],
    "denrées alimentaires": ["dɑ̃ʁe alimɑ̃tɛʁ"], "c'est bien fait": ["sɛ bjɛ̃ fɛ"],
    "accent aigu": ["aksɑ̃ teɡy"], "ouvrir les yeux": ["uvʁiʁ le zjø"],
    "se frayer un chemin": ["sə fʁeje œ̃ ʃəmɛ̃"], "santé !": ["sɑ̃te"],
    "porter un toast": ["pɔʁte œ̃ tost"], "WC": ["vese"], "de part en part": ["də paʁ ɑ̃ paʁ"],
    "manger à sa faim": ["mɑ̃ʒe a sa fɛ̃"], "reprendre ses esprits": ["ʁəpʁɑ̃dʁ se zɛspʁi"],
    "en alternance": ["ɑ̃ naltɛʁnɑ̃s"], "service des urgences": ["sɛʁvis de zyʁʒɑ̃s"],
    "mon amour": ["mɔ̃ namuʁ"], "tant qu'on y est": ["tɑ̃ kɔ̃ ni ɛ"],
    "ne plus en pouvoir": ["nə ply zɑ̃ puvwaʁ"], "parler à voix basse": ["paʁle a vwa bas"],
    "laisser entrevoir": ["lese ɑ̃tʁəvwaʁ"], "bien en chair": ["bjɛ̃ nɑ̃ ʃɛʁ"],
    "manquer à": ["mɑ̃ke a"], "donner une leçon à": ["dɔne yn ləsɔ̃ a"],
    "moins que rien": ["mwɛ̃ kə ʁjɛ̃"], "attendre un enfant": ["atɑ̃dʁ œ̃ nɑ̃fɑ̃"],
    "pas étonnant": ["pa zetɔnɑ̃"], "plus longtemps": ["ply lɔ̃tɑ̃"], "exposer à": ["ɛkspoze a"],
    "dans un délai de": ["dɑ̃ zœ̃ delɛ də"], "présenter ses excuses": ["pʁezɑ̃te se zɛkskyz"],
    "faire un excès de vitesse": ["fɛʁ œ̃ nɛksɛ də vitɛs"], "mon œil": ["mɔ̃ nœj"],
    "donner à manger à": ["dɔne a mɑ̃ʒe a"], "point c'est tout": ["pwɛ̃ sɛ tu"],
    "fruits et légumes": ["fʁɥi e leɡym"],
    "vingt-quatre heures sur vingt-quatre": ["vɛ̃tkatʁ œʁ syʁ vɛ̃tkatʁ"],
    "intenter un procès à": ["ɛ̃tɑ̃te œ̃ pʁɔsɛ a"], "ADN": ["adeɛn"], "partout où": ["paʁtu u"],
    "destiner à": ["dɛstine a"], "en chair et en os": ["ɑ̃ ʃɛʁ e ɑ̃ nɔs"],
    "coups et blessures": ["ku e blesyʁ"], "envoyer un e-mail à": ["ɑ̃vwaje œ̃ nimɛl a"],
    "sans expression": ["sɑ̃ zɛkspʁesjɔ̃"], "en hausse": ["ɑ̃ os"], "ninja": ["nindʒa"],
    "vente aux enchères": ["vɑ̃t o zɑ̃ʃɛʁ"], "dans son élément": ["dɑ̃ sɔ̃ nelemɑ̃"],
    "attentat à la bombe": ["atɑ̃ta a la bɔ̃b"], "à bien des égards": ["a bjɛ̃ de zeɡaʁ"],
    "méninge": ["menɛ̃ʒ"], "bouffir": ["bufiʁ"], "engoncer": ["ɑ̃ɡɔ̃se"], "épinier": ["epinje"],
    "atterrer": ["ateʁe"], "buissonnier": ["bɥisɔnje"], "torsader": ["tɔʁsade"],
    "styliser": ["stilize"], "barioler": ["baʁjɔle"], "hébéter": ["ebete"],
    "enchevêtrer": ["ɑ̃ʃəvetʁe"], "ulcérer": ["ylseʁe"], "boudiner": ["budine"],
    "clouter": ["klute"], "oripeau": ["ɔʁipo"], "indifférer": ["ɛ̃difeʁe"], "marbrer": ["maʁbʁe"],
    "métalliser": ["metalize"],
    # 1er janv. 2027 : les locutions et les mots de fr-082 à fr-089.
    "charentais": ["ʃaʁɑ̃tɛ"], "retraiter": ["ʁətʁɛte"], "retour en arrière": ["ʁətuʁ ɑ̃ naʁjɛʁ"],
    "sauter à cloche-pied": ["sote a klɔʃpje"], "lancer un appel": ["lɑ̃se œ̃ napɛl"],
    "mettre la main à la pâte": ["mɛtʁ la mɛ̃ a la pat"], "sans ordonnance": ["sɑ̃ zɔʁdɔnɑ̃s"],
    "marcher à quatre pattes": ["maʁʃe a katʁə pat"], "traverser à gué": ["tʁavɛʁse a ɡe"],
    "plus précisément": ["ply pʁesizemɑ̃"], "ONU": ["ony"], "bond en avant": ["bɔ̃ ɑ̃ navɑ̃"],
    "CD": ["sede"], "torréfier": ["tɔʁefje"], "Bouddha": ["buda"],
    "péter un câble": ["pete œ̃ kabl"], "couper en dés": ["kupe ɑ̃ de"],
    "forcer la main à": ["fɔʁse la mɛ̃ a"], "tout aussi": ["tu tosi"],
    "à parts égales": ["a paʁ zeɡal"], "comme neuf": ["kɔm nœf"], "Vénus": ["venys"],
    "PDG": ["pedeʒe"], "sans attaches": ["sɑ̃ zataʃ"], "cligner des yeux": ["kliɲe de zjø"],
    "de mauvais augure": ["də mɔvɛ zoɡyʁ"], "placer en garde à vue": ["plase ɑ̃ ɡaʁd a vy"],
    "IA": ["ia"], "tirer au flanc": ["tiʁe o flɑ̃"], "téléverser": ["televɛʁse"],
    "monter en épingle": ["mɔ̃te ɑ̃ nepɛ̃ɡl"], "remédier à": ["ʁəmedje a"],
    "consister en": ["kɔ̃siste ɑ̃"], "dommages et intérêts": ["dɔmaʒ e ɛ̃teʁɛ"],
    "non identifié": ["nɔ̃ nidɑ̃tifje"], "donner une fessée": ["dɔne yn fese"],
    "fard à joues": ["faʁ a ʒu"], "flouter": ["flute"], "déposer les armes": ["depoze le zaʁm"],
    "entrer en collision": ["ɑ̃tʁe ɑ̃ kɔlizjɔ̃"], "bien en vue": ["bjɛ̃ nɑ̃ vy"],
    "mise en accusation": ["miz ɑ̃ nakyzasjɔ̃"], "pas à la hauteur": ["pa a la otœʁ"],
    "soins intensifs": ["swɛ̃ zɛ̃tɑ̃sif"], "vidéoprojecteur": ["videopʁɔʒɛktœʁ"],
    "identifiants": ["idɑ̃tifjɑ̃"], "UE": ["yə"], "punaiser": ["pynɛze"], "grand air": ["ɡʁɑ̃ tɛʁ"],
    "ancien étudiant": ["ɑ̃sjɛ̃ netydjɑ̃"], "sans interruption": ["sɑ̃ zɛ̃teʁypsjɔ̃"],
    "en abondance": ["ɑ̃ nabɔ̃dɑ̃s"], "non officiel": ["nɔ̃ nɔfisjɛl"], "en amont": ["ɑ̃ namɔ̃"],
    "enclin à": ["ɑ̃klɛ̃ a"], "prérequis": ["pʁeʁəki"], "bien informé": ["bjɛ̃ nɛ̃fɔʁme"],
    "prépayé": ["pʁepeje"], "règlement intérieur": ["ʁɛɡləmɑ̃ ɛ̃teʁjœʁ"], "goûter à": ["ɡute a"],
    "virelangue": ["viʁlɑ̃ɡ"], "entremêler": ["ɑ̃tʁəmele"], "hausser les épaules": ["ose le zepol"],
    "écrit à la main": ["ekʁi a la mɛ̃"], "jongler avec": ["ʒɔ̃ɡle avɛk"],
    "marchand ambulant": ["maʁʃɑ̃ ɑ̃bylɑ̃"], "bon enfant": ["bɔ nɑ̃fɑ̃"],
    "en un mot": ["ɑ̃ nœ̃ mo"], "sans égal": ["sɑ̃ zeɡal"], "dans les airs": ["dɑ̃ le zɛʁ"],
    "à son insu": ["a sɔ̃ nɛ̃sy"], "lever les yeux": ["ləve le zjø"],
    "verser un acompte": ["vɛʁse œ̃ nakɔ̃t"],
    "intoxication alimentaire": ["ɛ̃tɔksikasjɔ̃ alimɑ̃tɛʁ"], "cuiseur à riz": ["kɥizœʁ a ʁi"],
    "voie sans issue": ["vwa sɑ̃ zisy"], "sauter à la corde": ["sote a la kɔʁd"],
    "faire du baby-sitting": ["fɛʁ dy bebisitiŋ"], "garder des enfants": ["ɡaʁde de zɑ̃fɑ̃"],
    "sans égards": ["sɑ̃ zeɡaʁ"], "traîner avec": ["tʁɛne avɛk"], "encore moins": ["ɑ̃kɔʁ mwɛ̃"],
    "c'est dommage": ["sɛ dɔmaʒ"], "plisser les yeux": ["plise le zjø"],
    "sans intérêt": ["sɑ̃ zɛ̃teʁɛ"], "concorder avec": ["kɔ̃kɔʁde avɛk"],
    "passer à l'action": ["pase a laksjɔ̃"], "faire des affaires": ["fɛʁ de zafɛʁ"],
    "à cent pour cent": ["a sɑ̃ puʁ sɑ̃"], "pleurer à chaudes larmes": ["plœʁe a ʃod laʁm"],
    "de temps à autre": ["də tɑ̃ za otʁ"], "allons-y": ["alɔ̃zi"],
    # 1er janv. 2027 : les lots fr-090 à fr-094.
    "piquer une crise": ["pike yn kʁiz"],
    "tourner en ridicule": ["tuʁne ɑ̃ ʁidikyl"],
    "accuser à tort": ["akyze a tɔʁ"],
    "allez-y": ["alezi"],
    "manger un morceau": ["mɑ̃ʒe œ̃ mɔʁso"],
    "reconditionner": ["ʁəkɔ̃disjɔne"],
    "drap-housse": ["dʁa us"],
    "se faire des illusions": ["sə fɛʁ de zilyzjɔ̃"],
    "donut": ["dɔnœt"],
    "sens esthétique": ["sɑ̃s ɛstetik"],
    "hiérarchiser": ["jeʁaʁʃize"],
    "présélectionner": ["pʁeselɛksjɔne"],
    "cordon ombilical": ["kɔʁdɔ̃ ɔ̃bilikal"],
    "parentalité": ["paʁɑ̃talite"],
    "interdisciplinaire": ["ɛ̃tɛʁdisiplinɛʁ"],
    "induire en erreur": ["ɛ̃dɥiʁ ɑ̃ nɛʁœʁ"],
    "euthanasier": ["øtanazje"],
    "chimio": ["ʃimjo"],
    "galanga": ["ɡalɑ̃ɡa"],
    "ostraciser": ["ɔstʁasize"],
    "airfryer": ["ɛʁfʁajœʁ"],
    "réutilisable": ["ʁeytilizabl"],
    "hydroélectricité": ["idʁoelɛktʁisite"],
    "smoothie": ["smuzi"],
    "pitaya": ["pitaja"],
    "ramboutan": ["ʁɑ̃butɑ̃"],
    "on y va": ["ɔ̃ ni va"],
    "droits humains": ["dʁwa ymɛ̃"],
    "mangoustan": ["mɑ̃ɡustɑ̃"],
    "cryptomonnaie": ["kʁiptomɔnɛ"],
    "revenir en arrière": ["ʁəvniʁ ɑ̃ naʁjɛʁ"],
    "cloud": ["klawd"],
    "brief": ["bʁif"],
    "budgéter": ["bydʒete"],
    "mug": ["mœɡ"],
    "dosette": ["dozɛt"],
    "googler": ["ɡuɡle"],
    "cupcake": ["kœpkɛk"],
    "dézoomer": ["dezume"],
    "couper à travers": ["kupe a tʁavɛʁ"],
    "bloguer": ["blɔɡe"],
    "se donner des airs": ["sə dɔne de zɛʁ"],
    "ça m'est sorti de la tête": ["sa mɛ sɔʁti də la tɛt"],
    "tweet": ["twit"],
    "tweeter": ["twite"],
    "brownie": ["bʁoni"],
    "come-back": ["kɔmbak"],
    "reposer en paix": ["ʁəpoze ɑ̃ pɛ"],
    "caribéen": ["kaʁibeɛ̃"],
    "bagel": ["beɡœl"],
    "plus facile à dire qu'à faire": ["ply fasil a diʁ ka fɛʁ"],
    "consulter un médecin": ["kɔ̃sylte œ̃ medsɛ̃"],
    "chamallow": ["ʃamalo"],
    "mannequinat": ["mankina"],
    "parents adoptifs": ["paʁɑ̃ adɔptif"],
    "coaching": ["kotʃiŋ"],
    "c'est à prendre ou à laisser": ["sɛ ta pʁɑ̃dʁ u a lese"],
    "nugget": ["nœɡɛt"],
    "nacho": ["natʃo"],
    "slime": ["slajm"],
    "attends un peu": ["atɑ̃ œ̃ pø"],
    "adios": ["adjos"],
    "mener à la baguette": ["məne a la baɡɛt"],
    "cyborg": ["sibɔʁɡ"],
    "inarrêtable": ["inaʁɛtabl"],
    "superpouvoir": ["sypɛʁpuvwaʁ"],
    "newsletter": ["njuzlɛtœʁ"],
    "relecteur": ["ʁəlɛktœʁ"],
    "discours indirect": ["diskuʁ ɛ̃diʁɛkt"],
    "avion à réaction": ["avjɔ̃ a ʁeaksjɔ̃"],
    "prohiber": ["pʁɔibe"],
    "paraît-il": ["paʁɛtil"],
    "vert olive": ["vɛʁ ɔliv"],
    "lourd de sous-entendus": ["luʁ də suzɑ̃tɑ̃dy"],
    "replay": ["ʁiplɛ"],
    "quad": ["kwad"],
    "canopée": ["kanɔpe"],
    "skateur": ["skɛtœʁ"],
    "collaboratif": ["kɔlabɔʁatif"],
    "blackjack": ["blakdʒak"],
    "organisationnel": ["ɔʁɡanizasjɔnɛl"],
    "playlist": ["plɛlist"],
    "clim": ["klim"], "paramétrer": ["paʁametʁe"],
    "petit-enfant": ["pətitɑ̃fɑ̃"], "représaille": ["ʁəpʁezaj"], "dénuer": ["denɥe"],
    "pom-pom-girl": ["pɔmpɔmɡœʁl"], "boumer": ["bume"], "hirondeau": ["iʁɔ̃do"],
    "tronçonneur": ["tʁɔ̃sɔnœʁ"], "infécond": ["ɛ̃fekɔ̃"], "seoir": ["swaʁ"], "dépourvoir": ["depuʁvwaʁ"],
    # Des mots plus récents que Lexique, et des sigles.
    "associatif": ["asɔsjatif"], "périurbain": ["peʁiyʁbɛ̃"], "ruralité": ["ʁyʁalite"],
    "désertification": ["dezɛʁtifikasjɔ̃"], "HLM": ["aʃɛlɛm"], "surendettement": ["syʁɑ̃dɛtmɑ̃"],
    "présentiel": ["pʁezɑ̃sjɛl"], "burn-out": ["bœʁnawt"], "procrastiner": ["pʁɔkʁastine"],
    "chatbot": ["tʃatbɔt"], "emoji": ["emɔdʒi"], "émoticône": ["emɔtikon"], "selfie": ["sɛlfi"],
    "streaming": ["stʁimiŋ"], "gamer": ["ɡɛmœʁ"], "skatepark": ["skɛtpaʁk"], "VTT": ["vetete"],
    "paddle": ["padœl"], "ophtalmo": ["ɔftalmo"], "télétravailler": ["teletʁavaje"], "appli": ["apli"],
    "smartphone": ["smaʁtfɔn"], "hashtag": ["aʃtaɡ"], "blog": ["blɔɡ"], "blogueur": ["blɔɡœʁ"],
    "influenceur": ["ɛ̃flyɑ̃sœʁ"], "podcast": ["pɔdkast"], "hameçonnage": ["amsɔnaʒ"],
    "allocataire": ["alɔkatɛʁ"], "auto-entrepreneur": ["otoɑ̃tʁəpʁənœʁ"],
    "entrepreneuriat": ["ɑ̃tʁəpʁənœʁja"], "CDI": ["sedei"], "CDD": ["sedede"], "smic": ["smik"],
    "TVA": ["tevea"], "inclusif": ["ɛ̃klyzif"], "homophobie": ["ɔmɔfɔbi"], "transgenre": ["tʁɑ̃sʒɑ̃ʁ"],
    "doctorant": ["dɔktɔʁɑ̃"], "végan": ["veɡan"], "péremption": ["peʁɑ̃psjɔ̃"], "horodateur": ["ɔʁɔdatœʁ"],
    "incivilité": ["ɛ̃sivilite"], "cybersécurité": ["sibɛʁsekyʁite"], "cyberharcèlement": ["sibɛʁaʁsɛlmɑ̃"],
    "automatiser": ["otɔmatize"], "tartiflette": ["taʁtiflɛt"],
    # Des sigles, et des composés où une liaison se fait (ou justement pas).
    "IRM": ["iɛʁɛm"], "AVC": ["avese"], "EHPAD": ["epad"], "malvoyant": ["malvwajɑ̃"], "SDF": ["ɛsdeɛf"],
    "féminicide": ["feminisid"], "RIB": ["ʁib"], "CV": ["seve"], "pénibilité": ["penibilite"],
    "RTT": ["ɛʁtete"], "salarial": ["salaʁjal"], "GPS": ["ʒepeɛs"], "TGV": ["teʒeve"], "RER": ["ɛʁəɛʁ"],
    "RSA": ["ɛʁɛsa"], "CAF": ["kaf"], "CPAM": ["sepeaɛm"], "Urssaf": ["yʁsaf"], "SIRET": ["siʁɛt"],
    "APL": ["apeɛl"], "IVG": ["iveʒe"], "infox": ["ɛ̃fɔks"], "spam": ["spam"], "scroller": ["skʁɔle"],
    "pacser": ["pakse"], "Sénat": ["sena"], "sans-abri": ["sɑ̃zabʁi"],
    "crédit immobilier": ["kʁedi imɔbilje"], "pain au chocolat": ["pɛ̃ o ʃɔkɔla"],
    "chausson aux pommes": ["ʃosɔ̃ o pɔm"], "mise en examen": ["miz ɑ̃ nɛɡzamɛ̃"],
    "bracelet électronique": ["bʁaslɛ elɛktʁɔnik"], "clé USB": ["kle yɛsbe"],
    "sens interdit": ["sɑ̃s ɛ̃tɛʁdi"], "sens unique": ["sɑ̃s ynik"], "au cas où": ["o ka u"],
    "en effet": ["ɑ̃ nefɛ"], "au fur et à mesure": ["o fyʁ e a məzyʁ"], "tout à coup": ["tu ta ku"],
    "tout à fait": ["tu ta fɛ"], "tout à l'heure": ["tu ta lœʁ"], "de temps en temps": ["də tɑ̃ zɑ̃ tɑ̃"],
    "bon appétit": ["bɔ napeti"], "joyeux anniversaire": ["ʒwajø zanivɛʁsɛʁ"],
    "je vous en prie": ["ʒə vu zɑ̃ pʁi"], "tomber amoureux": ["tɔ̃be amuʁø"],
    "agent immobilier": ["aʒɑ̃ imɔbilje"], "pension alimentaire": ["pɑ̃sjɔ̃ alimɑ̃tɛʁ"],
    "permis à points": ["pɛʁmi a pwɛ̃"], "tension artérielle": ["tɑ̃sjɔ̃ aʁteʁjɛl"],
    "lait en poudre": ["lɛ ɑ̃ pudʁ"], "gel hydroalcoolique": ["ʒɛl idʁoalkɔlik"],
    "dessin animé": ["desɛ̃ anime"], "faux ami": ["fo zami"], "mariage pour tous": ["maʁjaʒ puʁ tus"],
    "à voix haute": ["a vwa ot"], "au plus": ["o plys"], "au plus tard": ["o ply taʁ"],
    "au plus tôt": ["o ply to"], "en haut": ["ɑ̃ o"], "en plein air": ["ɑ̃ plɛ nɛʁ"],
    "en plus": ["ɑ̃ plys"], "en attendant": ["ɑ̃ natɑ̃dɑ̃"], "en espèces": ["ɑ̃ nɛspɛs"],
    "par rapport à": ["paʁ ʁapɔʁ a"], "plus ou moins": ["ply zu mwɛ̃"], "tous les jours": ["tu le ʒuʁ"],
    "vis-à-vis de": ["vizavi də"], "d'autant plus": ["dotɑ̃ plys"],
    "de plus en plus": ["də ply zɑ̃ plys"], "de moins en moins": ["də mwɛ̃ zɑ̃ mwɛ̃"],
    "de mieux en mieux": ["də mjø zɑ̃ mjø"], "de plus": ["də plys"], "dans le but de": ["dɑ̃ lə byt də"],
    "s'en aller": ["sɑ̃ nale"], "faire des économies": ["fɛʁ de zekɔnɔmi"],
    "passer un examen": ["pase œ̃ nɛɡzamɛ̃"], "passer un coup de fil": ["pase œ̃ ku də fil"],
    "poser une question": ["poze yn kɛstjɔ̃"], "tomber en panne": ["tɔ̃be ɑ̃ pan"],
    "donner envie": ["dɔne ɑ̃vi"], "ça y est": ["sa jɛ"], "bon week-end": ["bɔ̃ wikɛnd"],
    "à plus tard": ["a ply taʁ"], "à tout à l'heure": ["a tu ta lœʁ"], "talons hauts": ["talɔ̃ o"],
    "vernis à ongles": ["vɛʁni a ɔ̃ɡl"], "carte SIM": ["kaʁt sim"], "Union européenne": ["ynjɔ̃ øʁɔpeɛn"],
    "Moyen Âge": ["mwajɛ naʒ"], "restaurant universitaire": ["ʁɛstɔʁɑ̃ ynivɛʁsitɛʁ"],
    "mise en œuvre": ["miz ɑ̃ nœvʁ"], "Jeux olympiques": ["ʒø zɔlɛ̃pik"],
    "gardien de but": ["ɡaʁdjɛ̃ də byt"], "premier étage": ["pʁəmjɛ ʁetaʒ"], "livret A": ["livʁɛ a"],
    "prélèvement automatique": ["pʁelɛvmɑ̃ otɔmatik"], "papier aluminium": ["papje alyminjɔm"],
    "papier à lettres": ["papje a lɛtʁ"], "chou de Bruxelles": ["ʃu də bʁysɛl"],
    "transports en commun": ["tʁɑ̃spɔʁ ɑ̃ kɔmœ̃"], "petit ami": ["pəti tami"],
    "enfant unique": ["ɑ̃fɑ̃ ynik"], "avoir droit à": ["avwaʁ dʁwa a"], "mettre fin à": ["mɛtʁ fɛ̃ a"],
    "tomber enceinte": ["tɔ̃be ɑ̃sɛ̃t"], "tomber à l'eau": ["tɔ̃be a lo"],
    "donner son avis": ["dɔne sɔ̃ navi"], "garder un secret": ["ɡaʁde œ̃ səkʁɛ"],
    "passer inaperçu": ["pase inapɛʁsy"], "aller à pied": ["ale a pje"], "arriver à": ["aʁive a"],
    "être en avance": ["ɛtʁ ɑ̃ navɑ̃s"], "bon anniversaire": ["bɔ nanivɛʁsɛʁ"],
    "vingt et un": ["vɛ̃ te œ̃"], "open space": ["ɔpɛn spɛs"], "fake news": ["fɛk njuz"],
    "tout de suite": ["tu də sɥit"],
    # 27 déc. : des locutions avec liaison, des pays et des villes.
    "en avoir marre": ["ɑ̃ navwaʁ maʁ"], "en avoir assez": ["ɑ̃ navwaʁ ase"],
    "en avoir ras le bol": ["ɑ̃ navwaʁ ʁa lə bɔl"], "n'avoir rien à voir": ["navwaʁ ʁjɛ̃ na vwaʁ"],
    "prendre part à": ["pʁɑ̃dʁ paʁ a"], "mettre en œuvre": ["mɛtʁ ɑ̃ nœvʁ"],
    "donner un coup de main": ["dɔne œ̃ ku də mɛ̃"], "passer à autre chose": ["pase a otʁ ʃoz"],
    "poser un lapin": ["poze œ̃ lapɛ̃"], "poser un problème": ["poze œ̃ pʁɔblɛm"],
    "se faire des amis": ["sə fɛʁ de zami"], "sauter aux yeux": ["sote o zjø"],
    "sauter une classe": ["sote yn klas"], "jeter un coup d'œil": ["ʒəte œ̃ ku dœj"],
    "appeler un chat un chat": ["aple œ̃ ʃa œ̃ ʃa"], "filer à l'anglaise": ["file a lɑ̃ɡlɛz"],
    "tourner en rond": ["tuʁne ɑ̃ ʁɔ̃"], "tourner autour du pot": ["tuʁne otuʁ dy po"],
    "coûter les yeux de la tête": ["kute le zjø də la tɛt"], "bien entendu": ["bjɛ̃ nɑ̃tɑ̃dy"],
    "tout au plus": ["tu to plys"], "tout au long de": ["tu to lɔ̃ də"], "pas encore": ["pa zɑ̃kɔʁ"],
    "du moins": ["dy mwɛ̃"], "au moins": ["o mwɛ̃"], "à mon avis": ["a mɔ̃ navi"],
    "à moins que": ["a mwɛ̃ kə"], "à tort et à travers": ["a tɔʁ e a tʁavɛʁ"], "en avance": ["ɑ̃ navɑ̃s"],
    "en un clin d'œil": ["ɑ̃ nœ̃ klɛ̃ dœj"], "sans arrêt": ["sɑ̃ zaʁɛ"],
    "sans aucun doute": ["sɑ̃ zokœ̃ dut"], "quant à": ["kɑ̃ ta"], "ce n'est pas grave": ["sə nɛ pa ɡʁav"],
    "c'est parti": ["sɛ paʁti"], "petit à petit": ["pəti ta pəti"], "tôt ou tard": ["to u taʁ"],
    "et ainsi de suite": ["e ɛ̃si də sɥit"], "mot à mot": ["mo ta mo"],
    "quelle heure est-il": ["kɛl œʁ ɛ til"], "sain et sauf": ["sɛ̃ e sof"], "pomme d'Adam": ["pɔm dadɑ̃"],
    "chaussures à talons": ["ʃosyʁ a talɔ̃"], "France": ["fʁɑ̃s"], "Allemagne": ["almaɲ"],
    "Angleterre": ["ɑ̃ɡlətɛʁ"], "Grande-Bretagne": ["ɡʁɑ̃d bʁətaɲ"], "États-Unis": ["etazyni"],
    "Japon": ["ʒapɔ̃"], "Chine": ["ʃin"], "Corée du Sud": ["kɔʁe dy syd"], "Corée du Nord": ["kɔʁe dy nɔʁ"],
    "Inde": ["ɛ̃d"], "Thaïlande": ["tajlɑ̃d"], "Laos": ["laɔs"], "Cambodge": ["kɑ̃bɔdʒ"],
    "Vietnam": ["vjɛtnam"], "Singapour": ["sɛ̃ɡapuʁ"], "Taïwan": ["tajwan"], "Hong Kong": ["ɔ̃ɡ kɔ̃ɡ"],
    "Indonésie": ["ɛ̃dɔnezi"], "Malaisie": ["malɛzi"], "Philippines": ["filipin"], "Birmanie": ["biʁmani"],
    "Espagne": ["ɛspaɲ"], "Portugal": ["pɔʁtyɡal"], "Italie": ["itali"], "Belgique": ["bɛlʒik"],
    "Luxembourg": ["lyksɑ̃buʁ"], "Grèce": ["ɡʁɛs"], "Pologne": ["pɔlɔɲ"], "Russie": ["ʁysi"],
    "Ukraine": ["ykʁɛn"], "Roumanie": ["ʁumani"], "Hongrie": ["ɔ̃ɡʁi"], "Australie": ["ɔstʁali"],
    "Nouvelle-Zélande": ["nuvɛl zelɑ̃d"], "Canada": ["kanada"], "Québec": ["kebɛk"], "Turquie": ["tyʁki"],
    "Iran": ["iʁɑ̃"], "Irak": ["iʁak"], "Syrie": ["siʁi"], "Liban": ["libɑ̃"], "Israël": ["isʁaɛl"],
    "Palestine": ["palɛstin"], "Arabie saoudite": ["aʁabi saudit"], "Maroc": ["maʁɔk"],
    "Algérie": ["alʒeʁi"], "Tunisie": ["tynizi"], "Égypte": ["eʒipt"], "Sénégal": ["seneɡal"],
    "Afrique du Sud": ["afʁik dy syd"], "Madagascar": ["madaɡaskaʁ"], "Brésil": ["bʁezil"],
    "Argentine": ["aʁʒɑ̃tin"], "Mexique": ["mɛksik"], "Cuba": ["kyba"], "Autriche": ["otʁiʃ"],
    "Suède": ["sɥɛd"], "Norvège": ["nɔʁvɛʒ"], "Danemark": ["danmaʁk"], "Finlande": ["fɛ̃lɑ̃d"],
    "Irlande": ["iʁlɑ̃d"], "Écosse": ["ekɔs"], "Asie": ["azi"], "Europe": ["øʁɔp"], "Afrique": ["afʁik"],
    "Amérique": ["ameʁik"], "Océanie": ["ɔseani"], "Antarctique": ["ɑ̃taʁktik"],
    "Moyen-Orient": ["mwajɛ nɔʁjɑ̃"], "Asie du Sud-Est": ["azi dy sydɛst"], "Atlantique": ["atlɑ̃tik"],
    "Méditerranée": ["mediteʁane"], "Alpes": ["alp"], "Pyrénées": ["piʁene"], "Seine": ["sɛn"],
    "Loire": ["lwaʁ"], "Rhône": ["ʁon"], "Mékong": ["mekɔ̃ɡ"], "Bretagne": ["bʁətaɲ"],
    "Normandie": ["nɔʁmɑ̃di"], "Provence": ["pʁɔvɑ̃s"], "Alsace": ["alzas"], "Guadeloupe": ["ɡwadlup"],
    "Martinique": ["maʁtinik"], "Île-de-France": ["il də fʁɑ̃s"], "Paris": ["paʁi"], "Londres": ["lɔ̃dʁ"],
    "Rome": ["ʁɔm"], "Pékin": ["pekɛ̃"], "Moscou": ["mɔsku"], "Hanoï": ["anɔj"],
    "Hô Chi Minh-Ville": ["o ʃi min vil"], "Saïgon": ["sajɡɔ̃"], "Nations unies": ["nasjɔ̃ zyni"],
    "taïwanais": ["tajwanɛ"],
    "sweat": ["swit"], "tutoriel": ["tytɔʁjɛl"], "tuto": ["tyto"], "wifi": ["wifi"], "liker": ["lajke"],
    "visio": ["vizjo"], "story": ["stɔʁi"], "buzz": ["bœz"], "geek": ["ɡik"], "relou": ["ʁəlu"],
    "chelou": ["ʃəlu"], "kiffer": ["kife"], "véner": ["venɛʁ"], "covoiturer": ["kɔvwatyʁe"],
    "crêperie": ["kʁɛpʁi"], "désabonner": ["dezabɔne"], "désencombrer": ["dezɑ̃kɔ̃bʁe"],
    "écoresponsable": ["ekoʁɛspɔ̃sabl"], "espresso": ["ɛspʁeso"], "houmous": ["umus"], "litchi": ["litʃi"],
    "microfibre": ["mikʁofibʁ"], "pesto": ["pɛsto"], "poêlée": ["pwale"],
    "consterner": ["kɔ̃stɛʁne"], "addictif": ["adiktif"], "malaisant": ["malɛzɑ̃"], "amaigrir": ["ameɡʁiʁ"],
    "aseptiser": ["asɛptize"], "cowboy": ["kobɔj"], "décentraliser": ["desɑ̃tʁalize"], "dégressif": ["deɡʁesif"],
    "entartrer": ["ɑ̃taʁtʁe"], "détartrer": ["detaʁtʁe"], "expresso": ["ɛkspʁeso"], "externaliser": ["ɛkstɛʁnalize"],
    "fort heureusement": ["fɔʁtøʁøzmɑ̃"], "improviste": ["ɛ̃pʁɔvist"], "gerçure": ["ʒɛʁsyʁ"], "habiliter": ["abilite"],
    "hypermétrope": ["ipɛʁmetʁɔp"], "intempérie": ["ɛ̃tɑ̃peʁi"], "juillettiste": ["ʒɥijetist"],
    "c'est pourquoi": ["sɛ puʁkwa"], "bon à rien": ["bɔ̃ na ʁjɛ̃"], "résister à": ["ʁeziste a"],
    "sans accroc": ["sɑ̃ zakʁo"], "en plus de": ["ɑ̃ plys də"], "plein à craquer": ["plɛ̃ a kʁake"],
    "coucher avec": ["kuʃe avɛk"], "garder un œil sur": ["ɡaʁde œ̃ nœj syʁ"], "mener à": ["məne a"],
    "en avant": ["ɑ̃ navɑ̃"], "tout neuf": ["tu nœf"], "monter en flèche": ["mɔ̃te ɑ̃ flɛʃ"],
    "c'est ça": ["sɛ sa"], "quoi de neuf": ["kwa də nœf"], "ne plus": ["nə ply"], "prêt à": ["pʁɛ a"],
    "d'un autre côté": ["dœ̃ notʁ kote"], "pas à pas": ["pa za pa"], "conformément à": ["kɔ̃fɔʁmemɑ̃ a"],
    "ruban adhésif": ["ʁybɑ̃ adezif"], "c'est du gâteau": ["sɛ dy ɡato"],
    # Faux dans Lexique.
    "peur": ["pœʁ"], "peuple": ["pœpl"], "tandis que": ["tɑ̃dikə"], "afin que": ["afɛ̃kə"],
    "parce que": ["paʁskə"], "probable": ["pʁɔbabl"], "diplômer": ["diplome"],
    "bingo": ["biŋɡo"], "gringo": ["ɡʁiŋɡo"], "ping-pong": ["piŋpɔ̃ɡ"], "open": ["ɔpɛn"],
    "challenge": ["ʃalɑ̃ʒ"], "junkie": ["dʒœŋki"], "baseball": ["bɛzbol"],
    "base-ball": ["bɛzbol"], "menuisier": ["mənɥizje"], "demi-million": ["dəmimiljɔ̃"],
    "ok": ["oke"], "zoo": ["zo"],
    "alcoolique": ["alkɔlik"], "alcoolo": ["alkɔlo"], "alcoolisme": ["alkɔlizm"],
    "fossile": ["fɔsil"], "coordonnée": ["kɔɔʁdɔne"], "coke": ["kɔk"],
}

VOWEL = "aiyuoOeE°2951@§"
# Les lettres qui se disent /o/ ou /ɔ/, dans l'ordre du mot. Un `o` nasal ou
# pris dans `ou`, `oi`, `oy`, `œ`, `oo` n'en est pas.
O_LETTERS = re.compile(r"eau|au|ô|(?<!c)oo|o[uùûiîyœ]|œu?|oe(?=[ui])|o[nm](?![aeiouyéèêëâîôûœhnm])|o")
# `o` fermé en syllabe ouverte, contre la règle.
CLOSED = re.compile(r"gross|foss|doss|otion")


def open_o(word, syll):
    """« ko-m@ » -> « kO-m@ », en suivant les lettres du mot."""
    letters = [m for m in O_LETTERS.finditer(word)
               if m.group() in ("eau", "au", "ô", "o")]
    sounds = [m.start() for m in re.finditer("[oO]", syll)]
    if len(letters) != len(sounds):
        return syll
    out = list(syll)
    for m, i in zip(letters, sounds):
        if m.group() != "o" or CLOSED.match(word, max(0, m.start() - 2)) \
                or CLOSED.match(word, max(0, m.start() - 1)) or CLOSED.match(word, m.start()):
            continue
        rest = syll[i + 1:]
        if (re.match(rf"-[^{VOWEL}z]", rest)              # ko-m@
                or re.match(rf"[^{VOWEL}z-]+-", rest)     # op-sER-ve
                or rest == "s"):                          # kOs-mos
            out[i] = "O"
    return "".join(out)


def to_ipa(word, syll):
    syll = open_o(word, syll)
    syll = re.sub(rf"o(?=R(?:[^{VOWEL}jw8-]*(?:-|$)))", "O", syll)
    if not word.startswith("dés"):
        syll = re.sub(r"e(?=k-|s-[tk])", "E", syll)
    if "eu" not in word and "œ" not in word:  # brevet : « bR2-vE »
        syll = syll.replace("2", "°")
    # prévenir : « pRE-v° » ; l'accent aigu dit /e/. (événement se dit avec ɛ.)
    if word.count("é") > syll.count("e") and word != "événement":
        syll = re.sub(r"E(?=-)", "e", syll, count=1)
    return "".join(API.get(c, c) for c in syll if c not in "- ")


def load():
    rows = collections.defaultdict(list)
    with open_lexique() as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            rows[r["ortho"].replace("oe", "œ")].append(r)
    return rows


def pronunciations(entry, rows):
    """['/pʁezidɑ̃/'] : une par prononciation, dans l'ordre des sens."""
    word = entry["word"]
    # Une entrée peut porter sa prononciation : elle l'emporte.
    if entry.get("ipa"):
        return entry["ipa"]
    if word in BY_HAND:
        return [f"/{p}/" for p in BY_HAND[word]]
    # « poêle », « moelle » s'écrivent oe dans Lexique, « cœur » aussi.
    key = word.replace("oe", "œ")
    found = rows.get(key, [])
    own = [r for r in found if r["lemme"].replace("oe", "œ") == key] or found
    out = []
    for sense in entry["senses"]:
        tags = POS.get(sense["pos"])
        fit = [r for r in own if tags and r["cgram"].split(":")[0] in tags]
        if fit:
            best = max(fit, key=lambda r: float(r["freqfilms2"] or 0))
            out.append(to_ipa(word, best["syll"]))
    if not out and own:
        out = [to_ipa(word, max(own, key=lambda r: float(r["freqfilms2"] or 0))["syll"])]
    if not out and re.search(r"[ '-]", word):
        out = [p for p in [composed(word, rows)] if p]
    return [f"/{p}/" for p in dict.fromkeys(out)]


# Ce que l'élision laisse : « d'accord » se dit /dakɔʁ/.
ELIDED = {"d": "d", "l": "l", "s": "s", "c": "s", "j": "ʒ", "n": "n", "m": "m", "t": "t", "qu": "k",
          "jusqu": "ʒysk", "quelqu": "kɛlk", "lorsqu": "lɔʁsk", "puisqu": "pɥisk"}
# Leur son change avec le mot suivant : on se tait.
UNSURE = {"plus", "tous", "six", "dix", "huit", "neuf", "vingt", "cent", "os", "but", "est", "moins"}


def composed(word, rows):
    """La prononciation d'un composé, mot à mot, ou None.

    None aussi dès qu'une liaison est possible (« petit ami », « en attendant ») :
    mieux vaut pas de prononciation qu'une fausse.
    """
    sounds, before = [], ""
    for part in re.split(r"[ -]", word.lower()):
        head = ""
        while "'" in part:
            left, part = part.split("'", 1)
            if left not in ELIDED:
                return None
            head += ELIDED[left]
        found = rows.get(part.replace("oe", "œ"))
        if not found or part in UNSURE:
            return None
        if before and not head and re.match(r"[aeiouyhàâéèêëîïôûœ]", part) and part not in ("oui", "onze"):
            silent = before[-1] in "sxztdnp" and not sounds[-1].endswith(tuple("szktdnp"))
            if silent or before.endswith("er") and sounds[-1].endswith("e"):
                return None
        best = max(found, key=lambda r: float(r["freqfilms2"] or 0))
        sounds.append(head + to_ipa(part, best["syll"]))
        before = part
    return " ".join(sounds)
