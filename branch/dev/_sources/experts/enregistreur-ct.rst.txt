.. _enregistreur-ct:

===================================
L’enregistreur de sonde de courant
===================================

L’enregistreur est un croquis autonome qui enregistre la chaîne de mesure du routeur (une tension et un courant), et un outil Python qui analyse l’enregistrement. Il dit si votre sonde de courant (TC) a besoin du filtre du firmware et, si oui, avec quels réglages. Il peut aussi conclure qu’aucun filtre n’est nécessaire.

.. note::
   L’enregistreur n’a pas encore été essayé sur une vraie carte. Il est vérifié par des tests, par le simulateur et par des enregistrements synthétiques.

À quoi ça sert
--------------

Une sonde à sortie courant se comporte comme un filtre passe-haut : quand une charge s’allume d’un coup, ce qui arrive à chaque commutation par trains d’ondes, son signal s’affaisse un peu puis se rétablit. Le firmware peut compenser cet effet avec un filtre, réglé par deux valeurs de ``calibration.h`` : un gain et un coefficient ``alpha``. Un gain de 0 désactive le filtre.

Les valeurs fournies diffèrent selon le routeur : en monophasé, les anciennes cartes ont des valeurs provisoires (gain 9, ``alpha`` 0,0011), réglées pour la sonde YHDC SCT-013-000 ; la nouvelle carte et le triphasé ont le filtre désactivé (gain 0). La nouvelle carte utilise des sondes à sortie tension, qui n’ont peut-être besoin d’aucun filtre. L’enregistreur mesure votre sonde, sur votre carte. Les valeurs trouvées ne valent que pour ce routeur : le monophasé et le triphasé n’échantillonnent pas au même rythme (312 et 624 µs entre deux mesures).

Sans filtre, le routeur ne perd pas d’énergie sur la durée : l’affaissement à l’allumage est rendu à l’extinction. Le filtre remet l’énergie dans les bonnes périodes secteur, ce qui compte pour les décisions que le routeur prend période par période.

Ce qu’il vous faut
------------------

- Le routeur, avec une seule charge branchée : un chauffe-eau (charge résistive), qui sert de référence. Les autres charges sont éteintes.
- En triphasé, la paire enregistrée est V1/I1 : le chauffe-eau doit être sur la phase 1, celle de la sonde I1.
- La sonde enregistrée ne doit voir que le courant du chauffe-eau. Une sonde réseau voit toute la maison et l’export du PV : passez-la autour du seul câble d’alimentation du chauffe-eau, ou enregistrez la nuit, tout le reste éteint. Remettez-la à sa place ensuite. La sonde CT2 du monophasé ne voit normalement que les charges routées.
- Un PC avec PlatformIO et Python 3, et le dépôt du firmware de votre routeur.

Choisir l’environnement
-----------------------

Le croquis se compile pour un routeur, une carte et une sonde. Chaque dépôt ne contient que les environnements de son routeur.

.. list-table::
   :header-rows: 1

   * - Environnement
     - Dépôt
     - Carte
     - Broche de la charge
     - Sonde
     - Réglages donnés
   * - ``three_phase_old``
     - PVRouter-3-phase
     - ancienne
     - D5
     - I1
     - ``lpf_gain``, ``alpha``
   * - ``three_phase_new``
     - PVRouter-3-phase
     - nouvelle
     - D5
     - I1
     - ``lpf_gain``, ``alpha``
   * - ``single_phase_old_seg``
     - PVRouter-1-phase
     - ancienne, afficheur 7 segments
     - D4
     - CT1
     - ``lpf_gainOldBoard``, ``alphaOldBoard``
   * - ``single_phase_old_oled``
     - PVRouter-1-phase
     - ancienne, OLED
     - D5
     - CT1
     - ``lpf_gainOldBoard``, ``alphaOldBoard``
   * - ``single_phase_new``
     - PVRouter-1-phase
     - nouvelle
     - D5
     - CT1
     - ``lpf_gainNewBoard``, ``alphaNewBoard``
   * - ``..._ct2`` (les trois cartes)
     - PVRouter-1-phase
     - comme ci-dessus
     - comme ci-dessus
     - CT2
     - aucun, pour information

Sur la carte à afficheur 7 segments, l’afficheur utilise les broches D5 à D9 : la charge y est pilotée par D4, la commande du triac. La charge passe par la sortie triac ou SSR du routeur, jamais par un relais. Pour une autre broche, le Readme de l’enregistreur explique le réglage ``CTR_LOAD_PIN``.

Pas à pas
---------

Les commandes partent de la racine du dépôt du firmware, puis du dossier ``analysis`` à partir de l’étape 3.

1. Installez l’outil Python (une fois) :

   .. code-block:: bash

      pip install -r analysis/ct_recorder/requirements.txt

2. Téléversez le croquis (remplacez l’environnement par le vôtre) :

   .. code-block:: bash

      cd dev/CtRecorder
      pio run -e three_phase_old -t upload
      cd ../..

   Le croquis est téléversé une seule fois : chaque capture lui envoie ensuite ses réglages par le port série.

3. Enregistrez sans filtre, au moins 3 minutes :

   .. code-block:: bash

      cd analysis
      python -m ct_recorder.capture COM3 --seconds 180 -o sans_filtre.ctr

   ``COM3`` est le port série du routeur. Le croquis refuse d’enregistrer pendant les 120 premières secondes après une mise sous tension ou une réinitialisation, le temps que la mesure se stabilise ; l’ouverture du port peut réinitialiser la carte. La capture attend : comptez environ 2 minutes de plus.

4. Analysez :

   .. code-block:: bash

      python -m ct_recorder.analyse sans_filtre.ctr --plots courbes

   Le rapport donne le filtre trouvé et le verdict. Le dossier ``courbes`` reçoit les courbes d’un allumage et d’une extinction.

5. Si un filtre est conseillé, vérifiez-le : enregistrez avec les valeurs du verdict, puis comparez les deux enregistrements. ``--filter`` prend d’abord ``alpha``, puis le gain ; les valeurs ci-dessous sont un exemple.

   .. code-block:: bash

      python -m ct_recorder.capture COM3 --seconds 180 --filter 0.004626 9.344 -o avec_filtre.ctr
      python -m ct_recorder.analyse sans_filtre.ctr --compare avec_filtre.ctr

Lire le résultat
----------------

Le rapport est en anglais.

- **« no filter needed »** : le filtre n’améliore pas la mesure au-delà de ce qui varie d’une impulsion à l’autre dans l’enregistrement. Laissez le gain à 0.
- **« filter needed »** : le verdict imprime les deux lignes à recopier dans ``calibration.h``, avec les noms de votre firmware et de votre carte (voir le tableau ci-dessus). Par exemple, pour une ancienne carte monophasée :

  .. code-block:: cpp

     inline constexpr float lpf_gainOldBoard{ 9.344 }; /**< setting this to 0 disables this extra processing */
     inline constexpr float alphaOldBoard{ 0.004626 };

  Ces valeurs sont un exemple : utilisez celles qu’affiche votre analyse.
- **CT2** : le firmware n’a pas de filtre pour CT2. « a filter would help » donne le filtre trouvé pour information, sans ligne pour ``calibration.h``.

Si l’analyse refuse (charge sur une autre phase que la sonde, courant non proportionnel à la tension, trop peu d’impulsions avec du courant parce que le thermostat du chauffe-eau a coupé…), le message dit pourquoi.

Pour en savoir plus
-------------------

Le Readme de l’enregistreur détaille le motif d’impulsions, les impulsions écartées, les limites de l’analyse et les fichiers :

- `Enregistreur, PVRouter-3-phase <https://github.com/FredM67/PVRouter-3-phase/blob/dev/dev/CtRecorder/README.md>`_
- `Enregistreur, PVRouter-1-phase <https://github.com/FredM67/PVRouter-1-phase/blob/dev/dev/CtRecorder/README.md>`_
