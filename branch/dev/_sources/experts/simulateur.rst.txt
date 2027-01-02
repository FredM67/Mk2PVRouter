.. _simulateur-reseau:

==========================
Le simulateur de réseau
==========================

Le simulateur de réseau, ``grid_sim``, fait tourner le firmware du routeur sur un ordinateur, branché sur une installation simulée : le réseau, la production PV, la consommation de la maison et les charges. Il montre ce que fait le routeur, période secteur après période secteur, sans carte, sans sonde et sans soleil.

Les deux dépôts du firmware, PVRouter-1-phase et PVRouter-3-phase, ont chacun leur simulateur, dans leur dossier ``sim/``. Ils fonctionnent de la même façon ; leurs différences sont signalées là où elles se présentent.

.. note::
   Cette page s’adresse aux curieux et à ceux qui modifient le firmware. Le routeur n’en a pas besoin pour fonctionner. Elle suppose que vous connaissez le fonctionnement général décrit dans :ref:`principe-fonctionnement`.

Ce que c’est
------------

Le firmware simulé est le vrai firmware : le fichier ``firmware.elf`` que produit la compilation, sans aucune modification. Il tourne dans `:term:`simavr <simavr>` <https://github.com/buserror/simavr>`_, un émulateur du microcontrôleur ATmega328P qui exécute ses instructions une à une, avec le nombre de cycles de la fiche technique.

Autour de ce microcontrôleur simulé, ``grid_sim`` construit l’installation :

- **Le réseau.** Les entrées analogiques reçoivent des sinusoïdes de tension et de courant (50 ou 60 Hz), calculées au cycle exact de chaque conversion de l’ADC. Le firmware les mesure comme sur la carte.
- **L’excédent.** Le scénario donne, au fil du temps, l’excédent de la maison : la production PV moins la consommation, positif quand la maison exporte. Le courant réseau est cet excédent, moins ce que prennent les charges qui conduisent. C’est ce courant que le firmware mesure et régule.
- **Les charges.** Chaque broche de sortie du firmware commande une charge résistive de puissance connue, à travers un triac idéal à passage par zéro : un changement de la broche ne prend effet qu’au passage par zéro suivant. Un relais, lui, suit sa broche tout de suite.
- **La radio.** Un modèle du module RFM69 est branché sur le bus SPI. Les charges distantes suivent les trames que le routeur envoie, reçues soit par un récepteur idéal, soit par le vrai firmware ``RemoteLoadReceiver``, qui tourne dans un autre ATmega328P simulé. Des trames peuvent être perdues exprès.
- **Les sondes de température.** Des DS18B20 simulées peuvent être branchées sur le bus 1-Wire. Le firmware les lit comme sur la carte.

Le routeur réagit à ce qu’il mesure en commandant ses broches, ce qui change le courant réseau qu’il mesure ensuite : la boucle de régulation est complète. Le schéma suivant montre comment les pièces s’assemblent.

.. graphviz::
   :align: center
   :caption: Les pièces du simulateur de réseau

   digraph simulateur {
      rankdir=LR;
      node [shape=box, style="rounded,filled", fillcolor="#f5f5f5", fontname="Helvetica", fontsize=11];
      edge [fontname="Helvetica", fontsize=10];

      scn [label="Scénario (.scn)\nexcédent au fil du temps,\ncharges, attentes", fillcolor="#fff3cd"];

      subgraph cluster_sim {
         label="grid_sim";
         labelloc="b";
         fontname="Helvetica";
         style="rounded,dashed";
         reseau [label="Réseau simulé\ntension, courants\nde chaque voie", fillcolor="#e3f2fd"];
         avr [label="simavr : ATmega328P\nexécutant firmware.elf\n(non modifié)", fillcolor="#e8f5e9"];
         charges [label="Charges simulées\ntriacs au passage par zéro,\nrelais, charges distantes", fillcolor="#e3f2fd"];
      }

      rapport [label="Rapport\njournal série, résumé,\nattentes réussies ou non,\nfichiers trace et events", fillcolor="#fff3cd"];

      scn -> reseau;
      scn -> charges [style=dashed, label="puissance\ndes charges"];
      reseau -> avr [label="entrées\nanalogiques (ADC)"];
      avr -> charges [label="broches\nde sortie, radio"];
      charges -> reseau [label="courant pris\npar les charges"];
      avr -> rapport [label="sortie série"];
      charges -> rapport [label="mises en marche,\nénergie"];
      reseau -> rapport [label="import, export"];
   }

Ce que le simulateur ne fait pas est dit plus bas, dans :ref:`simulateur-limites`.

Les différences entre les deux routeurs
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

- **Triphasé** : les 6 entrées analogiques reçoivent les trois tensions et les trois courants. Chaque charge est sur une phase, et passe au passage par zéro de sa propre phase. L’excédent et le bilan réseau sont donnés phase par phase.
- **Monophasé** : les 3 voies de la carte reçoivent la tension, le courant réseau (CT1) et le courant routé (CT2). CT2 voit la somme des charges locales et des relais qui conduisent ; le firmware en tire l’énergie routée qu’il affiche, et le simulateur la compare à ce qu’il a fait passer. Les entrées utilisées, la référence de l’ADC et l’étalonnage viennent d’un **fichier de carte** que le simulateur écrit à partir de ``calibration.h`` : les mêmes scénarios tournent sur les trois cartes (``OLD_SEG``, ``OLD_OLED``, ``NEW``).

Installer
---------

Le simulateur fonctionne sous Linux. Sous Windows, il fonctionne dans :term:`WSL <WSL>` (le sous-système Linux de Windows), avec une distribution comme Ubuntu : toutes les commandes de cette page se tapent dans un terminal WSL, pas dans PowerShell ni dans Git Bash. Clonez le dépôt du firmware dans le système de fichiers de WSL (par exemple dans votre dossier personnel ``~``) : c’est plus rapide que sous ``/mnt/c``.

Il faut :

- **gcc et make**, pour compiler ``grid_sim``, et la bibliothèque **libelf**. Sur Debian ou Ubuntu, par exemple :

  .. code-block:: bash

     sudo apt install build-essential libelf-dev

- **PlatformIO Core**, installé dans WSL, pour compiler le firmware. Il est distinct d’un PlatformIO installé sous Windows. Le `script d’installation de PlatformIO <https://docs.platformio.org/en/latest/core/installation/methods/installer-script.html>`__ l’installe dans ``~/.platformio`` ; ajoutez ensuite ``~/.platformio/penv/bin`` à votre ``PATH`` pour que la commande ``pio`` soit trouvée.
- **simavr**, qui vient du paquet PlatformIO ``platformio/tool-simavr`` :

  .. code-block:: bash

     pio pkg install -g -t platformio/tool-simavr

  Le ``Makefile`` le cherche dans ``~/.platformio/packages/tool-simavr``, là où cette commande l’installe. Lancer une fois les tests embarqués (``pio test -e uno_sim``, dans le dossier du firmware) l’installe aussi.

``grid_sim`` lui-même se compile tout seul, la première fois que vous lancez un scénario.

Compiler le firmware pour le simulateur
---------------------------------------

Le simulateur ne compile pas le firmware : il prend celui que PlatformIO a produit. Deux préparations sont nécessaires avant **chaque** compilation destinée au simulateur.

Le script ``sim_config.sh``
~~~~~~~~~~~~~~~~~~~~~~~~~~~

``sim/configs/sim_config.sh`` modifie les réglages du firmware dont le simulateur a besoin, quelles que soient les valeurs de ``config.h`` :

- la carte (réglage ``PCB_VERSION``) : par défaut l’ancienne carte, ``OLD`` en triphasé, ``OLD_SEG`` en monophasé ;
- la sortie série lisible (``SERIAL_OUTPUT_TYPE = SerialOutputType::HumanReadable``) : ``grid_sim`` lit les lignes de données que le firmware imprime ;
- en monophasé seulement, **trois charges locales** sur D5, D6 et D7 (script ``configs/three_loads.sh``) : le ``config.h`` livré n’en a qu’une, mais les scénarios en supposent trois.

Sur demande, il écrit aussi une autre intensité nominale des sondes dans ``calibration.h`` (``NEW 20``) et, en monophasé, une fréquence de 60 Hz dans ``config_system.h`` (``60Hz``). Le script modifie donc vos fichiers : remettez-les en état après la compilation (``git checkout``, ci-dessous).

La variable ``PVR_SIM_BUILD``
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Au démarrage, le firmware imprime une bannière à 9600 bauds avant de commencer à mesurer. La longueur de cette bannière, qui contient le nom de la branche git, décale tout le déroulement par rapport au scénario : en triphasé, un autre nom de branche suffit à déplacer l’import réseau de ``surplus_step`` de quelques centièmes de Wh. Avec ``PVR_SIM_BUILD`` définie, la compilation écrit le nom de branche que donne la CI (``N/A``), et le même code donne le même résultat partout.

La variable doit être présente **pendant la compilation** (``pio run``), c’est là qu’elle est lue : exportez-la avec ``export``, plutôt que de la placer seulement devant ``sim_config.sh``.

Les commandes
~~~~~~~~~~~~~

Toutes les commandes partent de la racine du dépôt.

PVRouter-3-phase :

.. code-block:: bash

   export PVR_SIM_BUILD=1
   sh sim/configs/sim_config.sh
   (cd Mk2_3phase_RFdatalog_temp && pio run -e basic)
   (cd Mk2_3phase_RFdatalog_temp && git checkout config.h version.h)

PVRouter-1-phase :

.. code-block:: bash

   export PVR_SIM_BUILD=1
   sh sim/configs/sim_config.sh
   (cd Mk2_1phase_RFdatalog_temp && pio run -e basic)
   (cd Mk2_1phase_RFdatalog_temp && git checkout config.h calibration.h config_system.h version.h)

La dernière ligne remet les fichiers que le script et la compilation ont modifiés (``version.h`` est réécrit par chaque compilation). Le firmware reste dans ``.pio/build/basic/firmware.elf``, où le simulateur le cherche. Si vous avez vous-même modifié ``config.h`` pour essayer un réglage, ne lancez pas ce ``git checkout`` sur ce fichier : il effacerait aussi vos changements.

Lancer les scénarios
--------------------

Tous les scénarios
~~~~~~~~~~~~~~~~~~

.. code-block:: bash

   make -C sim check
   make -C sim -j$(nproc) check     # la même chose, les scénarios en parallèle

``make check`` lance chaque scénario du dossier ``sim/scenarios`` et échoue si une seule attente n’est pas remplie (voir :ref:`simulateur-attentes`). La commande est la même dans les deux dépôts. Le triphasé a trois scénarios de base (``surplus_step``, ``clouds``, ``no_surplus``), le monophasé quatre (les mêmes et ``override_forced``).

Un seul scénario
~~~~~~~~~~~~~~~~

.. code-block:: bash

   make -C sim run SCN=scenarios/clouds.scn

``make run`` lance un scénario et affiche en plus la sortie série du firmware. Sans ``SCN``, il lance ``scenarios/surplus_step.scn``. En monophasé, ``BOARD=OLD_OLED`` ou ``BOARD=NEW`` choisit une autre carte (``OLD_SEG`` par défaut), à condition d’avoir compilé son firmware dans son propre dossier de construction (commandes dans la partie « The other boards… » du `sim/README.md du monophasé <https://github.com/FredM67/PVRouter-1-phase/blob/dev/sim/README.md>`__). Un autre firmware se donne avec ``FW=chemin/vers/firmware.elf``.

Les autres configurations
~~~~~~~~~~~~~~~~~~~~~~~~~

Le firmware de base n’a ni relais, ni charges distantes, ni sondes de température. Chaque autre configuration a son propre jeu de scénarios ou sa propre cible ``make``, et son propre firmware : ``sim_config.sh`` avec la bonne carte, souvent un correctif de ``sim/configs/`` appliqué à ``config.h``, puis une compilation dans un dossier à part (``PLATFORMIO_BUILD_DIR=.pio/build-…``), pour ne pas écraser le firmware de base.

.. list-table::
   :header-rows: 1
   :widths: 30 35 35

   * - Ce qui est vérifié
     - PVRouter-3-phase
     - PVRouter-1-phase
   * - Scénarios de base, ancienne carte
     - ``check``
     - ``check`` (``OLD_SEG``), ``check-old-oled``
   * - Nouvelle carte (référence interne 1,1 V)
     - ``check-new``
     - ``check-new``
   * - Nouvelle carte, sondes de 20 A
     - ``check-new20``
     - ``check-new20``
   * - Secteur 60 Hz
     - avec les relais, les sondes de température, la combinaison (cibles en ``60``)
     - ``check-60hz``
   * - Charges distantes (radio)
     - ``check-rf``
     - ``check-rf``
   * - Relais
     - ``check-relays``, ``check-relays60``
     - ``check-relays``
   * - Sondes de température
     - ``check-temp``, ``check-new-temp``, ``check-temp60``, ``check-new-temp60``
     - ``check-new-temp``, ``check-seg-temp`` (avec l’afficheur 7 segments)
   * - Tout à la fois (charges distantes, relais, températures)
     - ``check-combo``, ``check-new-combo``, ``check-combo60``, ``check-new-combo60``
     - --
   * - Même résultat d’une carte à l’autre
     - ``compare-boards``, ``compare-boards-20``, ``compare-ct``
     - ``compare-boards``, ``compare-old-oled``, ``compare-boards-20``, ``compare-ct``

Les cibles ``compare-…`` ne lancent rien : elles comparent les résumés laissés par les ``check`` précédents (import et export réseau, énergie de chaque charge, à 1 % ou 0,1 Wh près pour ``compare-boards``). Les commandes de compilation de chaque configuration sont dans le Readme du simulateur de chaque dépôt (liens en bas de page). Par exemple, pour les relais (deux relais sur D8 et D9) :

PVRouter-3-phase :

.. code-block:: bash

   export PVR_SIM_BUILD=1
   sh sim/configs/sim_config.sh
   git apply --unidiff-zero sim/configs/relays.patch
   (cd Mk2_3phase_RFdatalog_temp && PLATFORMIO_BUILD_DIR=.pio/build-relays pio run -e basic)
   (cd Mk2_3phase_RFdatalog_temp && git checkout config.h version.h)
   make -C sim check-relays

PVRouter-1-phase :

.. code-block:: bash

   export PVR_SIM_BUILD=1
   sh sim/configs/sim_config.sh
   sed -n '/^diff --git/,$p' sim/configs/relays.patch | patch -p1
   (cd Mk2_1phase_RFdatalog_temp && PLATFORMIO_BUILD_DIR=.pio/build-relays pio run -e basic)
   (cd Mk2_1phase_RFdatalog_temp && git checkout config.h calibration.h config_system.h version.h)
   make -C sim check-relays

Pour les charges distantes, les deux dépôts n’ont pas le même réglage par défaut : en triphasé, ``make -C sim check-rf`` fait tourner le firmware ``RemoteLoadReceiver`` dans chaque unité distante (``RX_NODES`` vaut ``15 16``, compilé par ``sim/build_receivers.sh``), et ``RX_NODES=`` revient aux récepteurs idéaux. En monophasé, c’est l’inverse : récepteurs idéaux par défaut, ``RX_NODES="15 16"`` pour le firmware récepteur.

Lire le rapport
---------------

Le rapport est en anglais. Il a trois parties : la sortie série du firmware (avec ``make run`` seulement), le résumé, et les attentes du scénario.

La sortie série
~~~~~~~~~~~~~~~

Chaque ligne imprimée par le firmware est précédée du temps simulé, en secondes, par exemple ``[  12.345 s]``. On y lit la bannière, puis les lignes de données que le firmware imprime toutes les 5 secondes, exactement comme sur un moniteur série branché sur la carte. Les lignes d’une unité distante simulée sont précédées de ``R<nœud>|``.

Le résumé
~~~~~~~~~

Le résumé commence par ``== grid_sim:``, le nom du scénario et la durée simulée. Si le firmware s’est planté, une ligne ``FIRMWARE CRASHED`` le dit. Chaque ligne commence par un mot qui dit de quoi elle parle :

- ``ADC`` et ``ADC ISR`` : la référence choisie par le firmware (ancienne ou nouvelle carte), puis les mesures de temps de l’interruption de l’ADC. Ces chiffres sont expliqués dans :ref:`temps-reel`.
- ``Datalog`` : le nombre de lignes de données lues, le nombre minimal de jeux d’échantillons par période secteur qu’elles annoncent, et, avec des sondes, chaque température ``T1``, ``T2``… avec sa plus petite et sa plus grande valeur. Le monophasé donne aussi la tension affichée.
- ``Load`` (une ligne par charge, par exemple ``D5``, ou ``R15.0`` pour le bit 0 de l’unité distante 15) : sa phase (en triphasé), sa puissance, le nombre de mises en marche, la part du temps où elle a conduit, l’énergie en Wh et l’instant de sa première mise en marche. La ligne suivante donne la **latence de commutation** : le délai entre le changement de la broche et le passage par zéro où la charge suit (moyen et maximal, en ms), et combien de ces passages étaient montants.
- ``Relay`` : les mêmes chiffres pour un relais, plus ses plus courtes périodes complètes de marche et d’arrêt, à comparer aux durées minimales réglées.
- ``RF`` (une ligne par nœud radio) : le nombre de trames envoyées, le plus grand écart entre deux trames, le temps d’antenne de chacune, les trames perdues et le nombre de fois où le récepteur a perdu la liaison. ``Receiver`` donne, pour chaque unité distante simulée, les trames reçues et celles manquées faute d’écoute.
- ``Grid`` : l’énergie importée et exportée sur toute la durée ; en triphasé, aussi phase par phase (``L1 import/export``…).
- ``Diverted`` (monophasé seulement) : l’énergie passée par CT2, et la dernière énergie et puissance routées affichées par le firmware.

.. _simulateur-attentes:

Les attentes
~~~~~~~~~~~~

Un scénario contient des **attentes** : ce que le routeur doit avoir fait. Par exemple, la charge sur D5 doit être en marche à 30 s, ou la puissance réseau moyenne doit rester entre −30 et −10 W pendant une fenêtre. Le rapport finit par la liste ``Expectations`` : une ligne ``PASS`` ou ``FAIL`` par attente, avec le numéro de sa ligne dans le scénario et la valeur mesurée, puis le total des attentes réussies (``<réussies>/<total> passed``).

``grid_sim`` se termine en erreur si une attente échoue ou si le firmware s’est planté : c’est ce qui fait échouer ``make check``, et la CI.

Les fichiers
~~~~~~~~~~~~

``make run`` et ``make check`` écrivent aussi, dans ``sim/out/`` :

- ``<scénario>-trace.csv`` : une ligne par période secteur, avec l’excédent et la puissance réseau (par phase en triphasé, et la puissance de CT2 en monophasé) et les charges qui conduisent (masque de bits) ;
- ``<scénario>-events.csv`` : chaque changement d’une charge, chaque trame radio et chaque perte de liaison, avec son instant.

Ces fichiers s’ouvrent dans un tableur pour tracer la régulation.

À quoi ça sert
--------------

- **Voir le routeur travailler.** Suivre période par période comment les charges entrent par priorité, comment le routeur tient le réseau autour de l’export visé, ce qui se passe quand un nuage passe.
- **Essayer un réglage avant de téléverser.** Après ``sim_config.sh``, modifiez ``config.h``, compilez et lancez un scénario. Le scénario doit correspondre à la configuration (voir les limites ci-dessous) : pour d’autres broches ou d’autres charges, il faut son propre fichier commun.
- **Vérifier une modification du firmware.** Les scénarios tournent à chaque pull request dans la CI des deux dépôts : une modification qui casse la régulation, les priorités ou la radio est vue avant d’arriver sur une carte. Le résultat est reproductible : le même firmware donne le même rapport à chaque fois.
- **Mesurer le temps réel.** Le simulateur compte exactement les cycles de l’interruption de l’ADC, ce qu’aucune mesure sur la carte ne donne aussi facilement : voir :ref:`temps-reel`.

.. _simulateur-limites:

Les limites
-----------

Le simulateur est un modèle. Ce qu’il ne reproduit pas, d’après le Readme de chaque dépôt :

- **La configuration du firmware.** Les scénarios correspondent au ``config.h`` par défaut en triphasé, et à celui que laisse ``sim_config.sh`` en monophasé (trois charges locales sur D5 à D7, broche de forçage D4), ou au correctif de leur dossier (``scenarios/rf``, ``scenarios/relays``, et ``scenarios/combo`` en triphasé). Une autre configuration a besoin de son propre ``common.scn``.
- **Des signaux idéaux.** Des sinusoïdes pures, sans bruit de l’ADC, sans déphasage des sondes, sans harmoniques. En monophasé, sans le comportement passe-haut des sondes (que compense le filtre de CT1 des anciennes cartes, voir :ref:`enregistreur-ct`).
- **L’étage de puissance.** Un triac idéal à passage par zéro et des charges résistives ; les relais basculent tout de suite, sans rebond.
- **La radio.** Une trame arrive intacte ou est perdue : pas de portée, de parasites, de collisions ni de trames abîmées. Le canal paraît toujours libre.
- **Les DS18B20.** Seulement les commandes que le firmware utilise en marche normale, une température fixe, une conversion de 750 ms, pas d’alimentation parasite, un bus parfait. La recherche des sondes (Search ROM), utilisée par le mode d’étalonnage pour lister les sondes, n’est pas simulée.
- **Le temps.** simavr exécute les vraies instructions avec leurs cycles de la fiche technique, mais les périphériques sont modélisés, pas reproduits exactement.

Le monophasé en ajoute quelques-unes : les comptes de l’ADC suivent l’étalonnage, pas un modèle des sondes, résistances de charge et diviseurs de chaque carte ; une erreur de choix de la référence de l’ADC ne se voit pas dans le simulateur (les tests natifs la vérifient) ; l’énergie routée est comptée en Wh entiers par le firmware, ce qui élargit les marges des attentes sur ces scénarios courts.

Écrire ou modifier un scénario
------------------------------

Un scénario est un fichier texte, dans ``sim/scenarios/``, avec une commande par ligne. ``#`` commence un commentaire. Un nouveau fichier de ce dossier devient tout seul une cible ``make`` (``check-<nom>``) et fait partie de ``make check`` ; la CI le prend aussi, sans changement des workflows.

Chaque scénario commence par ``include common.scn`` : ce fichier décrit le matériel du ``config.h`` de la simulation (les trois charges, la broche de forçage relâchée) et les attentes communes à tous les scénarios. Viennent ensuite la durée, l’excédent au fil du temps et les attentes.

Voici un extrait de ``scenarios/surplus_step.scn`` en triphasé, commentaires traduits (l’excédent est donné pour chaque phase) :

.. code-block:: text

   include common.scn
   duration 60

   # at <t s> <excédent L1> <L2> <L3>  (W, > 0 = export)
   at 0   -200 -200 -200   # la maison consomme
   at 15  -200 -200 -200
   at 15   800  800  800   # 2400 W d'excédent
   at 35   800  800  800

   expect 14 pin 5 off
   expect 30 pin 5 on
   expect 20 35 grid_avg -30 -10

Le même scénario en monophasé n’a qu’une valeur par ligne ``at`` (``at 15 1200``). Entre deux lignes ``at``, l’excédent varie en ligne droite ; deux lignes au même instant font une marche.

Les commandes les plus utiles :

.. list-table::
   :header-rows: 1
   :widths: 40 60

   * - Commande
     - Effet
   * - ``include <fichier>``
     - lit un autre fichier de scénario (chemin relatif)
   * - ``duration <s>``
     - durée simulée
   * - ``at <t> <W>`` (monophasé), ``at <t> <L1> <L2> <L3>`` (triphasé)
     - excédent en W à l’instant t (> 0 : export)
   * - ``load <broche> <W>`` (monophasé), ``load <broche> <phase> <W>`` (triphasé)
     - une charge résistive sur une broche de sortie du firmware
   * - ``relay …``, ``remote …``
     - une charge sur un relais, une charge sur une unité distante
   * - ``input <broche> <0|1> [<t>]``
     - niveau d’une broche d’entrée à partir de l’instant t (par exemple la broche de forçage)
   * - ``rf_drop <t0> <t1> [<nœud>]``, ``rf_loss <%>``
     - trames radio perdues dans une fenêtre, ou au hasard
   * - ``ds18b20 <broche> <°C> <code ROM>``
     - une sonde de température sur le bus 1-Wire de la broche
   * - ``expect <t> pin <p> on|off``
     - état d’une broche de sortie à l’instant t
   * - ``expect <t0> <t1> grid_avg <min> <max>``
     - puissance réseau moyenne (import > 0) sur une fenêtre
   * - ``expect switches <broche> <min> <max>``
     - nombre de mises en marche d’une charge ou d’un relais
   * - ``expect min_on <broche> <s>``, ``expect min_off <broche> <s>``
     - plus courte période de marche, ou d’arrêt, au moins égale à cette durée
   * - ``expect temperature <n> <min> <max>``
     - chaque température ``T<n>`` affichée reste dans l’intervalle
   * - ``expect diverted_wh <min> <max>`` (monophasé)
     - énergie routée affichée par le firmware

Il en existe d’autres, en particulier pour la radio et pour les mesures de temps de l’interruption (voir :ref:`temps-reel`) ; le Readme du simulateur les liste toutes.

Deux différences sont à connaître :

- **Triphasé** : le scénario donne aussi le secteur (``mains <Hz> <Vrms>``) et l’étalonnage (``vcal``, ``pcal``, les valeurs de ``calibration.h``), dans ``common.scn``. Si vous changez l’étalonnage de l’ancienne carte dans ``calibration.h``, changez-le aussi là : le simulateur doit produire les tensions et puissances que le firmware relit. Les cibles de la nouvelle carte lisent son étalonnage directement dans ``calibration.h``.
- **Monophasé** : le secteur, les entrées, la référence et l’étalonnage viennent du fichier de carte, écrit par ``sim/board_scn.sh`` ; le scénario ne décrit que l’installation.

Pour aller plus loin
--------------------

Le Readme du simulateur de chaque dépôt détaille chaque mesure, chaque configuration et sa compilation, et l’intégration à la CI :

- `Simulateur, PVRouter-3-phase <https://github.com/FredM67/PVRouter-3-phase/blob/dev/sim/README.md>`_
- `Simulateur, PVRouter-1-phase <https://github.com/FredM67/PVRouter-1-phase/blob/dev/sim/README.md>`_

Les mesures de temps de l’interruption, et ce qu’elles disent des marges du firmware, sont expliquées dans :ref:`temps-reel`.
