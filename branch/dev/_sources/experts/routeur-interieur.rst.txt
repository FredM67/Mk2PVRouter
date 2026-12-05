.. _routeur-interieur:

==========================
Le routeur de l’intérieur
==========================

Cette page décrit ce que fait le firmware entre la mesure et la commande des charges. Elle prend la suite de :ref:`principe-fonctionnement` et de :ref:`burst-fire-control`, qui expliquent le principe sans entrer dans le détail. Elle vaut pour les deux routeurs : le monophasé (dépôt PVRouter-1-phase, firmware ``Mk2_1phase_RFdatalog_temp``) et le triphasé (dépôt PVRouter-3-phase, firmware ``Mk2_3phase_RFdatalog_temp``). Là où ils diffèrent, c’est dit à l’endroit concerné.

Il suffit de savoir à peu près ce que sont un convertisseur analogique-numérique (:term:`ADC`), une interruption et une valeur efficace (:term:`RMS`). Rien à installer : la page s’appuie sur des schémas, et nomme les fichiers du firmware où vivent les mécanismes décrits.

Vue d’ensemble
--------------

Le routeur fait deux choses à des rythmes très différents. Une partie travaille au rythme de l’ADC, des milliers de fois par seconde : c’est l’**interruption** de l’ADC (ISR, *Interrupt Service Routine*). Elle mesure, calcule la puissance, remplit le :term:`réservoir d’énergie <Réservoir d’énergie>` et décide des charges. Le reste, sans urgence, tourne dans la boucle principale ``loop()`` : affichage des mesures, liaison série, radio, températures, relais.

.. graphviz::
   :caption: De la mesure à la commande des charges. En bleu, l’interruption de l’ADC ; en vert, la boucle principale.
   :align: center
   :alt: Chaîne capteurs, ADC, interruption, puissance par cycle, réservoir d’énergie, décision, triac ou relais

   digraph chaine {
       rankdir=TB;
       node [shape=box, style="rounded,filled", fontname="Arial", fontsize=11, fillcolor="#FFFFFF"];
       edge [fontname="Arial", fontsize=9];

       capteurs [label="Capteurs\ntension (ZMPT101K) et courant (CT)", fillcolor="#ECEFF1"];
       adc [label="ADC en mode libre\nun canal après l’autre,\nune conversion toutes les 104 µs", fillcolor="#ECEFF1"];

       subgraph cluster_isr {
           label="Interruption de l’ADC (à chaque conversion)";
           fontname="Arial"; fontsize=11;
           style="rounded,filled"; fillcolor="#E3F2FD"; color="#1976D2";
           echantillon [label="Échantillon\nmoins la composante continue,\nproduits V × I additionnés"];
           cycle [label="Puissance réelle d’un cycle secteur\n(d’un passage par zéro au suivant)"];
           reservoir [label="Réservoir d’énergie"];
           decision [label="Décision, une fois par cycle :\nune charge en marche ou à l’arrêt,\ndans l’ordre des priorités"];
       }

       triac [label="Étage de sortie triac\n(bascule au passage par zéro)", fillcolor="#FFF3E0"];

       subgraph cluster_loop {
           label="Boucle principale loop()";
           fontname="Arial"; fontsize=11;
           style="rounded,filled"; fillcolor="#E8F5E9"; color="#388E3C";
           datalog [label="Puissance et tension de la période\n(toutes les 5 s) : série, RF"];
           moyenne [label="Moyenne glissante\nde la puissance"];
           relais [label="Relais\n(décision une fois par seconde)"];
       }

       capteurs -> adc -> echantillon -> cycle -> reservoir -> decision -> triac;
       echantillon -> datalog [style=dashed, label="sommes de la période"];
       datalog -> moyenne -> relais;
   }

La chaîne de mesure
-------------------

Les capteurs
~~~~~~~~~~~~

Chaque phase mesurée a un capteur de tension, un petit transformateur (:term:`ZMPT101K` sur la carte universelle), et un capteur de courant, une pince ampèremétrique (:term:`CT`). Leurs signaux sont ramenés autour d’une tension de polarisation : l’ADC du microcontrôleur ne mesure que des tensions positives, et la sinusoïde oscille autour de ce point milieu.

- **Triphasé** : trois paires tension/courant, une par phase. Six canaux en tout, sur les entrées analogiques A0 à A5.
- **Monophasé** : une tension, le courant au point de raccordement (CT1) et, en option, le courant envoyé vers les charges (CT2). Trois canaux en tout. CT2 ne sert qu’à compter l’énergie routée ; la régulation n’utilise que CT1.

La référence de l’ADC
~~~~~~~~~~~~~~~~~~~~~

L’ADC compare chaque tension à une référence. Elle dépend de la carte, choisie par le réglage ``PCB_VERSION`` de ``config.h`` :

- **anciennes cartes** : la tension d’alimentation du microcontrôleur (AVcc), 5 V ou 3,3 V selon la carte ;
- **carte universelle** (rév. 6.0 et suivantes) : la référence interne de 1,1 V de l’ATmega328P, présente sur la broche AREF, où la carte la tamponne.

En monophasé, les deux anciennes cartes (afficheur 7 segments ou OLED) n’ont pas non plus les mêmes entrées : la carte à afficheur 7 segments mesure la tension sur A3, CT1 sur A5 et CT2 sur A4 ; la carte OLED et la carte universelle, la tension sur A0, CT1 sur A1 et CT2 sur A3.

Une conversion toutes les 104 µs
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

L’ADC tourne en **mode libre** (*free-running*) : chaque conversion lance la suivante, sans attendre le programme. Une conversion dure 13 cycles d’horloge de l’ADC, cadencée à 16 MHz / 128 = 125 kHz : 104 µs, soit 1664 cycles du processeur. À la fin de chaque conversion, l’interruption de l’ADC lit le résultat et le traite. Elle se déclenche donc environ 9600 fois par seconde.

Les canaux sont convertis l’un après l’autre, toujours dans le même ordre. Un tour complet donne un **jeu d’échantillons** :

- **triphasé** : V1, I1, V2, I2, V3, I3, soit six conversions, un jeu toutes les 624 µs, environ 32 jeux par cycle secteur à 50 Hz ;
- **monophasé** : V, CT1, CT2, soit trois conversions, un jeu toutes les 312 µs, environ 64 jeux par cycle à 50 Hz. CT2 est converti même sans capteur CT2 (l’échantillon est alors ignoré), pour que le rythme ne dépende pas des réglages.

.. graphviz::
   :caption: Ordre des conversions de l’ADC au début d’un cycle secteur triphasé, et la même durée en monophasé (schéma).
   :align: center
   :alt: Chronogramme des conversions V1 I1 V2 I2 V3 I3 en triphasé et V CT1 CT2 en monophasé, une toutes les 104 µs

   digraph sequence {
       node [shape=plaintext, fontname="Arial", fontsize=10];
       t [label=<
       <TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="4">
         <TR>
           <TD BORDER="0" ALIGN="RIGHT"><B>temps (µs)</B></TD>
           <TD BORDER="0" WIDTH="44">0</TD><TD BORDER="0" WIDTH="44">104</TD><TD BORDER="0" WIDTH="44">208</TD><TD BORDER="0" WIDTH="44">312</TD>
           <TD BORDER="0" WIDTH="44">416</TD><TD BORDER="0" WIDTH="44">520</TD><TD BORDER="0" WIDTH="44">624</TD><TD BORDER="0" WIDTH="44">728</TD>
           <TD BORDER="0" WIDTH="44">832</TD><TD BORDER="0" WIDTH="44">936</TD><TD BORDER="0" WIDTH="44">1040</TD><TD BORDER="0" WIDTH="44">1144</TD>
           <TD BORDER="0" WIDTH="44">1248</TD>
         </TR>
         <TR>
           <TD BORDER="0" ALIGN="RIGHT"><B>Triphasé</B></TD>
           <TD WIDTH="44" BGCOLOR="#BBDEFB">V1</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">I1</TD><TD WIDTH="44" BGCOLOR="#BBDEFB">V2</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">I2</TD>
           <TD WIDTH="44" BGCOLOR="#BBDEFB">V3</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">I3</TD><TD WIDTH="44" BGCOLOR="#BBDEFB">V1</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">I1</TD>
           <TD WIDTH="44" BGCOLOR="#BBDEFB">V2</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">I2</TD><TD WIDTH="44" BGCOLOR="#BBDEFB">V3</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">I3</TD>
           <TD WIDTH="44" BGCOLOR="#BBDEFB"><B>V1</B></TD>
         </TR>
         <TR>
           <TD BORDER="0"></TD>
           <TD COLSPAN="6">un jeu : 624 µs</TD><TD COLSPAN="6">jeu suivant</TD><TD BORDER="0"></TD>
         </TR>
         <TR>
           <TD BORDER="0"></TD>
           <TD BORDER="0" COLSPAN="4" ALIGN="LEFT">↑ passage par zéro de V1 confirmé</TD>
           <TD BORDER="0" COLSPAN="6"></TD>
           <TD BORDER="0" COLSPAN="3" ALIGN="RIGHT">décision des charges ↑</TD>
         </TR>
         <TR><TD BORDER="0" COLSPAN="14"> </TD></TR>
         <TR>
           <TD BORDER="0" ALIGN="RIGHT"><B>Monophasé</B></TD>
           <TD WIDTH="44" BGCOLOR="#BBDEFB">V</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">CT1</TD><TD WIDTH="44" BGCOLOR="#FFF9C4">CT2</TD>
           <TD WIDTH="44" BGCOLOR="#BBDEFB">V</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">CT1</TD><TD WIDTH="44" BGCOLOR="#FFF9C4">CT2</TD>
           <TD WIDTH="44" BGCOLOR="#BBDEFB">V</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">CT1</TD><TD WIDTH="44" BGCOLOR="#FFF9C4">CT2</TD>
           <TD WIDTH="44" BGCOLOR="#BBDEFB">V</TD><TD WIDTH="44" BGCOLOR="#FFE0B2">CT1</TD><TD WIDTH="44" BGCOLOR="#FFF9C4">CT2</TD>
           <TD WIDTH="44" BGCOLOR="#BBDEFB">V</TD>
         </TR>
         <TR>
           <TD BORDER="0"></TD>
           <TD COLSPAN="3">un jeu : 312 µs</TD><TD COLSPAN="3">jeu suivant</TD>
           <TD COLSPAN="3">jeu suivant</TD><TD COLSPAN="3">jeu suivant</TD><TD BORDER="0"></TD>
         </TR>
       </TABLE>>];
   }

En triphasé, la décision tombe deux jeux après le passage par zéro de V1 confirmé, soit environ 1,25 ms plus tard (voir plus bas). En monophasé, elle se prend au milieu du cycle, après le passage par zéro descendant ; le chronogramme ne la montre pas.

Le courant d’une phase est mesuré 104 µs après sa tension (208 µs pour CT2 en monophasé). À 50 Hz, ce décalage vaut environ 2° : négligeable pour la puissance d’une charge résistive.

L’ADC ne peut pas recevoir le choix du canal suivant au dernier moment. Quand l’interruption s’exécute, la conversion suivante a déjà démarré : l’interruption prépare donc le canal d’après (registre :term:`ADMUX <ADMUX>`). Les conséquences de ce fonctionnement sur le temps disponible font l’objet de :ref:`temps-reel`.

Des échantillons à la puissance
-------------------------------

Retirer la composante continue
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Chaque échantillon brut contient la tension de polarisation, qu’il faut retirer pour retrouver la sinusoïde. Le firmware l’estime en continu sur la tension : un filtre passe-bas très lent (un intégrateur) suit sa valeur moyenne, et la valeur retirée est remise à jour à chaque passage par zéro descendant. Le courant utilise la même estimation que la tension de sa phase : les deux signaux partagent la même polarisation, et l’estimation de la tension est plus sûre qu’une valeur théorique de milieu d’échelle.

Il reste toujours un petit écart. Il ne gêne pas : multiplié par une tension sinusoïdale, un décalage constant du courant s’annule sur un cycle entier. C’est une des raisons pour lesquelles la puissance est calculée cycle par cycle, d’un passage par zéro au suivant.

Pour les sondes qui se comportent comme un filtre passe-haut, un filtre optionnel peut encore corriger le courant (réglages ``lpf_gain`` et ``alpha`` de ``calibration.h`` en triphasé ; en monophasé, ``lpf_gainOldBoard``/``alphaOldBoard`` et ``lpf_gainNewBoard``/``alphaNewBoard``, un jeu par type de carte) : voir :ref:`enregistreur-ct`.

La fenêtre d’un cycle secteur
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Le signe de la tension, une fois la composante continue retirée, donne les passages par zéro. Pour qu’un parasite ne suffise pas à déclarer un passage, le changement de signe doit tenir deux échantillons de suite.

Le firmware additionne, pour chaque échantillon, le produit tension × courant, et compte les jeux d’échantillons. Au passage par zéro montant suivant, le cycle est complet : la somme divisée par le nombre de jeux donne la **puissance réelle moyenne** du cycle, en unités de l’ADC. Le coefficient d’étalonnage ``f_powerCal`` (voir :ref:`etalonnage-triphase` ou :ref:`etalonnage-monophase`) la convertit en watts. Une puissance moyenne sur un cycle de 20 ms, c’est aussi une énergie : celle que le cycle a échangée avec le réseau.

Pour éviter une division, coûteuse, dans l’interruption à chaque cycle, une table calculée à la compilation donne ``f_powerCal / n`` pour chaque nombre de jeux ``n`` attendu (32 ± 4 en triphasé, 64 ± 4 en monophasé, à 50 Hz). Un cycle de longueur inattendue, au démarrage ou si une phase manque, est ramené à la plus petite longueur de la table.

Le signe compte : dans l’interruption, la somme est positive quand le foyer exporte. Les données affichées suivent la convention inverse, un import est positif.

**Triphasé.** Chaque phase a sa propre fenêtre, du passage par zéro montant de *sa* tension au suivant, sa propre somme et son propre compte. À chaque fin de cycle d’une phase, sa contribution entre dans le réservoir : avec neutre, cela arrive tous les tiers de cycle environ, une phase après l’autre. Il n’y a qu’un réservoir pour les trois phases : le routeur équilibre leur **somme**, comme le compteur.

Le démarrage
~~~~~~~~~~~~

Après une mise sous tension, le firmware attend 3 s (le temps d’ouvrir le moniteur série), puis encore 3 s pour que les filtres de composante continue se stabilisent. Pendant ce temps, il mesure mais ne commande aucune charge.

Le réservoir d’énergie
----------------------

Ce qu’il représente
~~~~~~~~~~~~~~~~~~~

Le réservoir d’énergie (*energy bucket* dans le code) cumule, cycle après cycle, l’énergie échangée avec le réseau : l’export le remplit, l’import le vide. Son niveau ne dit pas « combien de surplus il y a maintenant », mais « de combien l’export a dépassé l’import ces derniers cycles ». C’est ce cumul qui permet de router une puissance qui n’est pas celle d’une charge entière : la charge est mise en marche quand le réservoir est haut, arrêtée quand il est bas, et la moyenne sur plusieurs cycles colle au surplus.

Sa contenance est la **zone de travail**, réglée par ``WORKING_ZONE_IN_JOULES`` dans ``config_system.h`` :

- **triphasé** : 3600 J, soit 1 Wh ;
- **monophasé** : 360 J, soit 0,1 Wh, comme dans les croquis *fasterControl* de Robin Emley dont il dérive.

Le niveau est borné entre 0 et cette contenance, une fois par cycle : un long export ou un long import ne fait pas déborder le réservoir, et le routeur réagit tout de suite quand la situation s’inverse.

Les seuils, et comment ils bougent
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Une fois par cycle, le niveau est comparé à deux seuils (``load_priorities.h``, identique dans les deux firmwares) :

- au-dessus du **seuil haut**, la première charge à l’arrêt, dans l’ordre des priorités, passe en marche ;
- au-dessous du **seuil bas**, la dernière charge en marche passe à l’arrêt.

Une seule charge change à chaque cycle. Par défaut, les deux seuils sont au milieu du réservoir. Un mode « anti-flicker », choisi par une constante de ``processing.cpp`` (``outputMode``) et non par ``config.h``, les écarte à 40 % et 60 % de la contenance.

Après chaque changement, une **période de transition** laisse au changement le temps de se voir dans le réservoir. Pendant les 2 cycles qui suivent, seule la charge qui vient de changer peut changer de nouveau, et le seuil suit le niveau : s’il continue de monter, le seuil haut monte avec lui. Le seuil garde ensuite cette valeur tant que le réservoir reste dans sa moitié haute, et ne revient à sa valeur par défaut que quand le niveau passe dans l’autre moitié (de même, en miroir, pour le seuil bas).

L’effet est simple. Avec plusieurs charges, la deuxième ne démarre que si le réservoir continue de monter au-delà du niveau atteint après le démarrage de la première, c’est-à-dire si la première ne suffit pas à absorber le surplus.

.. graphviz::
   :caption: Le niveau du réservoir, ses seuils, et un exemple de commutation (schéma, pas une mesure).
   :align: center
   :alt: Jauge du réservoir d’énergie avec ses seuils, et suite de cycles où une charge de 3 kW absorbe un surplus de 1 kW

   digraph reservoir {
       rankdir=TB;
       node [shape=plaintext, fontname="Arial", fontsize=10];
       jauge [label=<
       <TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="5">
         <TR><TD BGCOLOR="#90CAF9" WIDTH="60"><B>plein</B></TD><TD ALIGN="LEFT" BALIGN="LEFT">contenance : 3600 J (tri), 360 J (mono)<BR/>le niveau n’ira pas au-dessus</TD></TR>
         <TR><TD BGCOLOR="#BBDEFB" HEIGHT="40">haut</TD><TD ALIGN="LEFT" BALIGN="LEFT">au-dessus du seuil haut :<BR/>la première charge à l’arrêt passe en marche</TD></TR>
         <TR><TD BGCOLOR="#E3F2FD"><B>milieu</B></TD><TD ALIGN="LEFT">seuils par défaut (mode normal)</TD></TR>
         <TR><TD BGCOLOR="#FFF3E0" HEIGHT="40">bas</TD><TD ALIGN="LEFT" BALIGN="LEFT">au-dessous du seuil bas :<BR/>la dernière charge en marche passe à l’arrêt</TD></TR>
         <TR><TD WIDTH="44" BGCOLOR="#FFE0B2"><B>vide</B></TD><TD ALIGN="LEFT">0 : le niveau n’ira pas au-dessous</TD></TR>
       </TABLE>>];

       exemple [label=<
       <TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="4">
         <TR><TD BORDER="0" ALIGN="RIGHT"><B>cycle</B></TD>
           <TD>1</TD><TD>2</TD><TD>3</TD><TD>4</TD><TD>5</TD><TD>6</TD><TD>7</TD><TD>8</TD><TD>9</TD></TR>
         <TR><TD BORDER="0" ALIGN="RIGHT"><B>niveau / milieu</B></TD>
           <TD>+10 J</TD><TD>−30 J</TD><TD>−10 J</TD><TD>+10 J</TD><TD>−30 J</TD><TD>−10 J</TD><TD>+10 J</TD><TD>−30 J</TD><TD>−10 J</TD></TR>
         <TR><TD BORDER="0" ALIGN="RIGHT"><B>décision</B></TD>
           <TD>marche</TD><TD>arrêt</TD><TD>rien</TD><TD>marche</TD><TD>arrêt</TD><TD>rien</TD><TD>marche</TD><TD>arrêt</TD><TD>rien</TD></TR>
         <TR><TD BORDER="0" ALIGN="RIGHT"><B>charge 3 kW</B></TD>
           <TD BGCOLOR="#FFB74D">marche</TD><TD></TD><TD></TD><TD BGCOLOR="#FFB74D">marche</TD><TD></TD><TD></TD><TD BGCOLOR="#FFB74D">marche</TD><TD></TD><TD></TD></TR>
         <TR><TD BORDER="0" COLSPAN="10" ALIGN="LEFT">surplus 1 kW, soit 20 J par cycle à 50 Hz ; la charge en marche consomme 60 J par cycle</TD></TR>
       </TABLE>>];

       jauge -> exemple [style=invis];
   }

L’exemple de droite suit une seule charge de 3 kW avec un surplus de 1 kW. Chaque cycle ajoute 20 J au réservoir ; un cycle avec la charge en marche en retire 60. Au-dessus du milieu, la charge démarre ; le cycle suivant, le niveau est passé dessous, elle s’arrête ; il faut ensuite deux cycles pour remonter. La charge marche donc un cycle sur trois : 1 kW en moyenne, le surplus. C’est la commande par trains d’ondes (*burst fire*). Le schéma ignore le petit export voulu et le délai du triac, décrits ci-dessous.

Pourquoi un petit export voulu
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Le routeur ne vise pas exactement zéro. À chaque cycle, il retire du réservoir l’énergie d’une puissance fixe, ``REQUIRED_EXPORT_IN_WATTS`` de ``config_system.h`` (20 W par défaut). Pour le réservoir, tout se passe comme si le foyer exportait 20 W de moins : l’équilibre s’établit donc autour de 20 W d’export. Comme la puissance au point de raccordement oscille d’un cycle à l’autre (la charge est en marche ou à l’arrêt), cette marge fait pencher les écarts du côté de l’export plutôt que de l’import facturé.

Une valeur négative fait l’inverse : le routeur importe en permanence cette puissance, ce qui peut être utile à une installation en zéro injection pour amorcer la production solaire.

Un second réglage, ``DIVERSION_START_THRESHOLD_WATTS`` (0 W par défaut), retarde le début du routage : tant que le routage n’a pas commencé, c’est cette puissance qui est retirée à chaque cycle, à la place de la première. Le routage commence quand le réservoir dépasse le seuil haut par défaut ; il retombe à l’arrêt quand la charge prioritaire est restée à l’arrêt plus d’une seconde. Il sert surtout aux installations avec batteries, qui doivent se charger d’abord.

Décider des charges
-------------------

Une fois par cycle, dans l’ordre des priorités
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

La décision se prend dans l’interruption, une fois par cycle secteur. Les charges sont rangées par priorité ; la première charge à l’arrêt est la prochaine à démarrer, la dernière en marche la prochaine à s’arrêter. La rotation des priorités, si elle est activée, réordonne cette liste entre deux cycles.

Ensuite, les états logiques deviennent des états physiques : une charge est en marche si elle est forcée (marche forcée, heures creuses), ou si le routage est autorisé et que sa décision est « en marche ». Les broches des triacs sont écrites dans la foulée (en monophasé, deux appels CT2 plus tard, environ 0,6 ms) ; pour les charges distantes, la trame radio est préparée, et envoyée plus tard par la boucle principale.

**Triphasé.** La décision se prend deux jeux d’échantillons après le passage par zéro montant de V1 confirmé, environ 1,25 ms plus tard, sur le réservoir tel qu’il est à ce moment-là.

**Monophasé.** La décision se prend au milieu du cycle, sur une **prévision** (``fast_control.h``, d’après le *fasterControl* de Robin Emley). Au passage par zéro descendant, la puissance moyenne de la première demi-période est connue : le firmware en déduit le niveau qu’aura le réservoir à la fin du cycle, comme si la seconde moitié ressemblait à la première. Quelques jeux plus tard (le quatrième de la demi-période négative, environ 1 ms après le passage par zéro confirmé), il décide sur ce niveau prévu.

Le passage par zéro et le triac
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Le microcontrôleur ne commande pas le triac directement. L’étage de sortie contient un optocoupleur à détection de passage par zéro (MOC3043M), qui n’amorce le triac qu’au prochain passage par zéro de la tension qu’il voit. À l’arrêt, le triac conduit jusqu’à la fin de l’alternance en cours. Une charge démarre et s’arrête donc toujours au passage par zéro, quel que soit le moment où la broche change.

C’est pourquoi la décision n’est pas prise sur l’échantillon même du passage par zéro, mais quelques échantillons plus tard : la tension est alors assez loin du zéro pour que l’optocoupleur attende sûrement le passage suivant.

- **Triphasé** : la broche change environ 1,25 ms après le passage par zéro montant de V1 confirmé. Une charge sur L1 change d’état au passage par zéro descendant qui suit, une demi-période après le passage montant ; une charge sur L2 ou L3, au prochain passage par zéro de sa propre phase.
- **Monophasé** : la broche change au milieu du cycle ; la charge change d’état au passage par zéro montant suivant, c’est-à-dire au début du cycle suivant. C’est une demi-période plus tôt qu’avec une décision prise après ce passage par zéro, et c’est tout l’intérêt de la prévision.

Les relais, plus lents
~~~~~~~~~~~~~~~~~~~~~~

Un relais ne supporte pas d’être commuté à chaque cycle. Les relais de routage (``RELAY_DIVERSION``) ont donc leur propre logique, dans la boucle principale (``relay_engine.h``) :

- ils ne regardent pas le réservoir, mais une **moyenne glissante** de la puissance totale (une moyenne exponentielle, mise à jour à chaque période de datalog ; sa durée est ``RELAY_FILTER_DELAY``, 2 minutes par défaut), qui lisse le passage des nuages ;
- chaque relais a un seuil de surplus pour démarrer et un seuil d’import pour s’arrêter, en watts, et des durées minimales de marche et d’arrêt, en minutes ;
- la décision se prend une fois par seconde ; les relais démarrent dans l’ordre de la liste et s’arrêtent dans l’ordre inverse ; après tout changement, aucun relais ne change pendant 60 secondes.

Un triac peut ainsi régler finement le surplus pendant qu’un relais prend une grosse charge par paliers.

Interruption et boucle principale
---------------------------------

Le partage est strict : tout ce qui doit suivre le rythme du réseau est dans l’interruption, tout ce qui peut attendre est dans ``loop()``. La boucle principale ne fait jamais attendre l’interruption ; l’inverse non plus : la boucle n’écrit sur la liaison série que ce que le tampon accepte, sans attendre.

.. list-table::
   :header-rows: 1
   :widths: 30 70

   * - Où, à quel rythme
     - Quoi
   * - Interruption, à chaque conversion (104 µs)
     - Lecture de l’échantillon, retrait de la composante continue, sommes V × I et V², passages par zéro. En monophasé avec afficheur 7 segments, le rafraîchissement de l’afficheur, une fois par jeu.
   * - Interruption, une fois par cycle
     - Contribution du cycle au réservoir, décision, écriture des broches des triacs, préparation des trames des charges distantes.
   * - Interruption, toutes les 5 s
     - Copie des sommes de la période de datalog (``DATALOG_PERIOD_IN_SECONDS``, 5 s par défaut, 30 s au plus) pour la boucle principale.
   * - ``loop()``, à chaque passage
     - Écriture progressive de la sortie série, envoi des trames radio des charges distantes.
   * - ``loop()``, au plus une fois par cycle
     - Pendant le tour de lecture de chaque période de datalog, une transaction avec les sondes de température :term:`DS18B20` (bus :term:`1-Wire`), juste après le travail de l’interruption pour ce cycle.
   * - ``loop()``, chaque seconde
     - Heures creuses, marches forcées, entrées de routage et d’arrêt du routeur, relais, rotation des priorités, LED de vie.
   * - ``loop()``, toutes les 5 s
     - Puissance et tension de la période en watts et en volts, moyenne des relais, températures, envoi du datalog par radio et sur la liaison série.

Les deux parties communiquent par quelques variables partagées et des drapeaux : un « nouveau cycle » levé par l’interruption à chaque cycle, un « datalog prêt » à la fin de chaque période. Dans l’autre sens, la boucle donne chaque seconde à l’interruption l’autorisation de routage et les charges forcées.

Les différences entre les routeurs
----------------------------------

Les deux firmwares partagent leurs fichiers, leurs réglages et leur logique de décision (``load_priorities.h`` et ``energy_bucket.h`` sont les mêmes). Les différences :

.. list-table::
   :header-rows: 1
   :widths: 28 36 36

   * -
     - Monophasé
     - Triphasé
   * - Voies de l’ADC
     - V, CT1, CT2 : un jeu toutes les 312 µs
     - V1, I1, V2, I2, V3, I3 : un jeu toutes les 624 µs
   * - Réservoir d’énergie
     - 360 J (0,1 Wh)
     - 3600 J (1 Wh), un seul pour les trois phases
   * - Puissance par cycle
     - une somme, celle de CT1
     - une somme par phase, chacune sur sa propre fenêtre
   * - Moment de la décision
     - au milieu du cycle, sur le niveau prévu en fin de cycle (``fast_control.h``)
     - environ 1,25 ms après le passage par zéro montant de V1 confirmé, sur le niveau mesuré
   * - Travail de l’interruption à chaque cycle
     - réparti sur les appels qui suivent la conversion de CT2, une tâche par appel
     - dans les appels des passages par zéro (contribution de chaque phase, datalog) et dans celui de la décision
   * - Énergie routée mesurée
     - oui, avec CT2 (compteur en Wh, afficheur)
     - non

Le travail réparti du monophasé tient au temps : chaque appel de l’interruption doit écrire le registre ADMUX à temps, même quand il a dû attendre la fin d’un créneau d’un échange avec les sondes de température. Le détail est dans :ref:`temps-reel`.

En 3 × 230 V sans neutre
------------------------

Ce réseau utilise le firmware triphasé sans modification (voir :ref:`choix-configuration`). Seul le câblage change (voir :ref:`raccordement en 3 × 230 V <raccordement-3x230>`) : l’une des trois phases, A, raccordée sur la borne N du routeur, sert de référence. Le canal V1 mesure alors la tension de la phase B par rapport à A, le canal V2 celle de la phase C par rapport à A ; la borne L3 n’est pas raccordée et il n’y a pas de CT3, si bien que le troisième canal ne mesure presque rien et n’ajoute rien à la somme. Le firmware ne le sait pas : il additionne les puissances de ses phases comme d’habitude, et cette somme de deux puissances est bien la puissance totale échangée avec le réseau (méthode des deux wattmètres, :term:`théorème de Blondel <Théorème de Blondel>`). Prise seule, chacune des deux puissances n’a pas de sens physique ; le réservoir, lui, ne voit que la somme. Les décisions suivent les passages par zéro de V1, comme en triphasé avec neutre.

Pour aller plus loin
--------------------

- :ref:`simulateur-reseau` : voir ces mécanismes à l’œuvre, sans carte, sur un réseau simulé.
- :ref:`temps-reel` : pourquoi le temps de l’interruption est compté, et comment on le mesure.
- Le code, sur la branche ``dev`` : `processing.cpp (triphasé) <https://github.com/FredM67/PVRouter-3-phase/blob/dev/Mk2_3phase_RFdatalog_temp/processing.cpp>`_, `processing.cpp (monophasé) <https://github.com/FredM67/PVRouter-1-phase/blob/dev/Mk2_1phase_RFdatalog_temp/processing.cpp>`_, `load_priorities.h <https://github.com/FredM67/PVRouter-3-phase/blob/dev/Mk2_3phase_RFdatalog_temp/load_priorities.h>`_, `energy_bucket.h <https://github.com/FredM67/PVRouter-3-phase/blob/dev/Mk2_3phase_RFdatalog_temp/energy_bucket.h>`_, `adc_chain.h (triphasé) <https://github.com/FredM67/PVRouter-3-phase/blob/dev/Mk2_3phase_RFdatalog_temp/adc_chain.h>`_, `fast_control.h <https://github.com/FredM67/PVRouter-1-phase/blob/dev/Mk2_1phase_RFdatalog_temp/fast_control.h>`_, `relay_engine.h <https://github.com/FredM67/PVRouter-3-phase/blob/dev/Mk2_3phase_RFdatalog_temp/relay_engine.h>`_.
