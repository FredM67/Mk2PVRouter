.. _temps-reel:

=====================
Mesurer le temps réel
=====================

.. note::
   Cette page s’adresse à ceux qui modifient le firmware, ou qui veulent comprendre pourquoi ses délais sont serrés et comment on les vérifie. Pour utiliser le routeur, elle n’est pas nécessaire.

Le routeur mesure en continu : le convertisseur analogique-numérique (:term:`ADC`) de l’:term:`ATmega328P` enchaîne les conversions sans pause, et chaque conversion terminée déclenche une :term:`interruption <Interruption (ISR)>` qui traite l’échantillon. Ce travail a une échéance fixe. Si le firmware la manque, rien ne plante : le routeur continue de tourner, mais avec des mesures fausses. Cette page explique ce budget de temps, ce qui se passe quand on le dépasse, et comment le simulateur de réseau le mesure.

Elle suppose connue la séquence des canaux de l’ADC, décrite dans :ref:`routeur-interieur`. Pour installer et lancer le simulateur, voir :ref:`simulateur-reseau`.

Le budget : 104 µs par conversion
---------------------------------

L’ADC tourne en mode libre (*free-running*) : chaque conversion qui se termine lance aussitôt la suivante, et lève l’interruption de fin de conversion (``ISR(ADC_vect)`` dans ``processing.cpp``). Il y a donc **une interruption par conversion**, à un rythme que rien ne vient ralentir.

Ce rythme est fixé par le matériel :

- le processeur tourne à 16 MHz ;
- l’horloge de l’ADC est divisée par 128, soit 125 kHz ;
- une conversion dure 13 horloges de l’ADC, soit 13 × 128 = **1664 cycles du processeur**, ou **104 µs**.

Entre deux interruptions, il y a donc 1664 cycles, à partager entre l’interruption elle-même, les autres interruptions (port série, horloge) et la boucle principale ``loop()``.

Les deux routeurs n’enchaînent pas le même nombre de canaux :

- le **triphasé** convertit six canaux, V1, I1, V2, I2, V3, I3 : un jeu complet d’échantillons toutes les 6 × 104 = 624 µs, soit environ 32 jeux par période secteur à 50 Hz ;
- le **monophasé** convertit trois canaux, V, I1 (CT1, réseau) et I2 (CT2, courant routé) : un jeu toutes les 3 × 104 = 312 µs, soit environ 64 jeux par période à 50 Hz.

Le budget de 1664 cycles par appel est le même pour les deux : seul le nombre d’appels par jeu change.

Le choix du canal : ADMUX, une conversion d’avance
--------------------------------------------------

Le canal à convertir se choisit dans le registre ``ADMUX``. En mode libre, une conversion prend le canal présent dans ``ADMUX`` au moment où elle démarre. Or, quand l’interruption d’une conversion N s’exécute, la conversion N+1 a **déjà démarré**, avec l’ancien contenu d’``ADMUX``. La valeur que l’interruption écrit ne sert donc pas à la conversion suivante, mais à **celle d’après**, N+2.

C’est pourquoi, après chaque conversion, le firmware écrit le canal situé deux pas plus loin dans la séquence (``channelAfterNext()`` dans ``adc_chain.h``) :

- en triphasé, après V1 il écrit V2, après I1 il écrit I2, … après V3 il écrit V1 ;
- en monophasé, la séquence n’a que trois canaux : deux pas plus loin, c’est un pas en arrière. Après V il écrit I2, après I1 il écrit V, après I2 il écrit I1.

Une fenêtre entre 128 et 1664 cycles
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

L’écriture d’``ADMUX`` doit tomber dans une fenêtre précise, comptée depuis le **début de la conversion en cours** (l’instant où l’interruption est levée) :

- **pas avant 128 cycles.** La fiche technique de l’ATmega328P n’autorise un changement de canal qu’une horloge de l’ADC (128 cycles) ou plus après le début d’une conversion. Plus tôt, la conversion qui vient de démarrer risque de prendre déjà le nouveau canal ;
- **pas après 1664 cycles.** À 1664 cycles, la conversion suivante démarre. Une écriture plus tardive la manque : cette conversion garde l’ancien canal.

Le firmware écrit donc ``ADMUX`` à la **fin** de l’interruption, pour être sûr que 128 cycles se sont écoulés. Les deux routeurs ont la même ligne, dans ``processing.cpp`` :

.. code-block:: cpp

   // Set ADMUX at the end of the interrupt to ensure at least 128 CPU cycles
   // have passed since the trigger event (ATmega328p datasheet requirement)
   ADMUX = _ctx->admux;

La fenêtre est comptée depuis le début de la conversion, pas depuis l’entrée dans l’interruption. Quand les interruptions sont coupées un moment, par exemple pendant un créneau d’un échange avec une sonde :term:`DS18B20` sur le bus :term:`1-Wire`, l’interruption de l’ADC démarre en retard et dispose d’autant moins de temps pour atteindre son écriture.

.. graphviz::
   :caption: Trois conversions successives : l’interruption de la conversion N choisit le canal de N+2
   :align: center
   :alt: Chronologie de trois conversions de l’ADC, de l’interruption et de l’écriture d’ADMUX

   digraph chrono_admux {
       bgcolor=transparent;
       node [shape=plaintext, fontname="Arial", fontsize=11];

       chrono [label=<
       <TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="6">
         <TR>
           <TD BGCOLOR="#ECEFF1"><B>cycles depuis t0</B></TD>
           <TD BGCOLOR="#ECEFF1">avant t0</TD>
           <TD BGCOLOR="#ECEFF1">0 à 128</TD>
           <TD BGCOLOR="#ECEFF1" COLSPAN="2">128 à 1664</TD>
           <TD BGCOLOR="#ECEFF1">1664 à 1792</TD>
           <TD BGCOLOR="#ECEFF1">1792 à 3328</TD>
         </TR>
         <TR>
           <TD BGCOLOR="#ECEFF1"><B>ADC</B></TD>
           <TD BGCOLOR="#E3F2FD">conversion N<BR/>canal A</TD>
           <TD BGCOLOR="#BBDEFB" COLSPAN="3">conversion N+1 : canal B<BR/>(écrit par l’interruption de N-1)</TD>
           <TD BGCOLOR="#C8E6C9" COLSPAN="2">conversion N+2 : canal C<BR/>(écrit par l’interruption de N)</TD>
         </TR>
         <TR>
           <TD BGCOLOR="#ECEFF1"><B>interruption</B></TD>
           <TD></TD>
           <TD BGCOLOR="#FFF9C4" COLSPAN="2">interruption de N :<BR/>lit et traite l’échantillon A</TD>
           <TD BGCOLOR="#A5D6A7"><B>ADMUX ← C</B><BR/>(en dernier)</TD>
           <TD BGCOLOR="#FFF9C4" COLSPAN="2">interruption de N+1 :<BR/>traite B, puis ADMUX ← D</TD>
         </TR>
         <TR>
           <TD BGCOLOR="#ECEFF1"><B>écriture d’ADMUX</B></TD>
           <TD></TD>
           <TD BGCOLOR="#FFCDD2">trop tôt :<BR/>N+1 prendrait<BR/>le nouveau canal</TD>
           <TD BGCOLOR="#DCEDC8" COLSPAN="2">permise</TD>
           <TD BGCOLOR="#FFCDD2">trop tôt</TD>
           <TD BGCOLOR="#DCEDC8">permise</TD>
         </TR>
         <TR>
           <TD BGCOLOR="#ECEFF1" COLSPAN="7">t0 : fin de N, début de N+1, interruption levée. Écrite après 1664 cycles, la valeur C arrive trop tard : N+2 garde le canal B.</TD>
         </TR>
       </TABLE>
       >];
   }

Quand l’interruption est trop longue
------------------------------------

Un appel de l’interruption qui dure plus d’une conversion (plus de 1664 cycles) est un **dépassement**. L’interruption suivante attend, et si l’écriture d’``ADMUX`` elle-même tombe après le début de la conversion suivante, une conversion garde le canal précédent.

Le firmware n’a aucun moyen de s’en apercevoir. Le résultat de l’ADC est un simple nombre, sans indication du canal converti : le firmware le range sous le canal qu’il attendait. Un échantillon de tension peut ainsi être traité comme un courant, ou l’inverse. C’est un **échantillon mal classé**. Il ne provoque ni erreur, ni redémarrage, ni plantage. Il fausse les calculs qui en dépendent : puissance de la période, détection du passage par zéro, niveau du réservoir d’énergie, et donc les décisions sur les charges. Le routeur a l’air de fonctionner, il route simplement moins bien, ou de travers.

Une écriture trop précoce (moins de 128 cycles après le début de la conversion) a le même effet possible, dans l’autre sens : la conversion qui vient de démarrer peut prendre le nouveau canal, et son échantillon est mal classé.

Ces défauts ne se voient pas en regardant le routeur. Il faut les mesurer, et c’est ce que fait le simulateur.

Ce que mesure le simulateur
---------------------------

Le simulateur de réseau (``grid_sim``) exécute le firmware non modifié dans simavr, qui exécute chaque instruction avec le nombre de cycles que donne la fiche technique. Il chronomètre chaque appel de l’interruption et chaque écriture d’``ADMUX`` au cycle près. En fin de scénario, son rapport contient notamment ces lignes (format du triphasé ; les valeurs sont remplacées par des noms) :

.. code-block:: text

   ADC       conversion period <min>-<max> cycles (expected 1664), <n> conversions
   ADC       <n> samples filed under the wrong channel
   ADC       ADMUX written <min>-<max> cycles after its conversion started (at least 128), min at <t> s
   ADC ISR   average <moyenne> cycles, max <max> cycles (<µs> us) at <t> s, <n> of <total> calls over 1664 cycles
   Datalog   <n> lines, min sample sets per mains cycle <min>-<max>
   1-Wire    <n> slots with interrupts off for long (resets, 0s written), in the mains cycle at <a>-<b> deg

Comment les lire :

Période de conversion (*conversion period*)
   Elle doit valoir 1664 cycles. Le simulateur s’arrête en échec sinon : c’est une garde sur le modèle d’ADC lui-même, pas sur le firmware.

Durée de l’interruption (*ADC ISR average / max*)
   La durée exacte de ``ISR(ADC_vect)``, en moyenne et au pire. Le **maximum** est le chiffre qui compte face à l’échéance : c’est l’appel le plus lent qui risque de la manquer. La moyenne dit surtout combien de temps processeur reste à ``loop()``, qui n’en manque pas. Le monophasé donne en plus le canal et la position dans la période secteur (en degrés) de l’appel le plus long, et le maximum par canal et par demi-période.

Dépassements (*ISR overruns*, ``<n> of <total> calls over 1664 cycles``)
   Le nombre d’appels plus longs qu’une conversion. C’est un signal d’alarme : la marge est consommée.

Échantillons mal classés (*samples filed under the wrong channel*)
   Le simulateur sait quel canal chaque conversion a réellement converti, et le compare à la séquence attendue. Les deux premiers tours après le démarrage de l’ADC sont ignorés : ils remplissent le décalage de deux conversions d’``ADMUX``. Ce nombre doit être **zéro**. Un seul échantillon mal classé est une mesure fausse.

Délai d’:term:`ADMUX <ADMUX>` (*ADMUX written … cycles after its conversion started*)
   Le temps entre le début d’une conversion et l’écriture d’``ADMUX`` qui suit, au plus court et au plus long. Le minimum doit rester à 128 cycles ou plus (le rapport ajoute ``TOO EARLY`` sinon). Le maximum doit rester sous 1664 : l’écart entre ce maximum et 1664 est la marge réelle. C’est ce chiffre qui révèle une écriture trop précoce : l’ADC simulé verrouille le canal dès le début de la conversion, donc une écriture précoce n’y produit jamais d’échantillon mal classé.

   Une écriture trop tardive ne se lit pas de la même façon dans les deux simulateurs. En triphasé, une écriture après 1664 cycles se compte depuis la conversion *suivante* : elle apparaît comme un délai minuscule, marqué ``TOO EARLY``, et s’accompagne d’échantillons mal classés. Un ``TOO EARLY`` avec des échantillons mal classés signale donc une écriture **tardive**. Le monophasé compte à part les écritures tardives (``ADMUX written … times past the start of the next conversion``), avec le canal de l’appel fautif, et les liste dans le fichier d’événements.

Nombre minimal de jeux d’échantillons (*min sample sets per mains cycle*)
   La valeur que le firmware publie lui-même dans son datalog : le plus petit nombre de jeux d’échantillons vus sur une période secteur. En théorie, environ 32 en triphasé et 64 en monophasé à 50 Hz. Les scénarios exigent une valeur à peine inférieure ; un nombre plus bas indique que des échantillons manquent dans la période.

Bus 1-Wire
   Pour lire une sonde de température, la bibliothèque OneWire coupe les interruptions pendant certains créneaux : une réinitialisation (70 µs) et chaque 0 écrit (65 µs), soit environ 1100 cycles. Pendant ce temps, l’interruption de l’ADC attend, et sa fenêtre pour écrire ``ADMUX`` rétrécit d’autant. Le rapport compte ces créneaux et donne les angles de la période secteur (phase L1 en triphasé) où ils tombent. Le firmware lance au plus un échange par période, juste après le travail du passage par zéro (``temp_schedule.h``), pour que ces créneaux tombent parmi les appels ordinaires, les plus courts. À la lecture, on vérifie que les angles restent à l’écart des appels lourds de la période.

Les limites vérifiées
~~~~~~~~~~~~~~~~~~~~~

Les scénarios du simulateur transforment ces chiffres en conditions (``expect``), et un scénario échoue si l’une d’elles n’est pas tenue :

- ``expect admux_delay_min 128`` : dans le ``scenarios/common.scn`` des deux dépôts, la règle de la fiche technique ;
- ``expect misfiled_samples`` et ``expect isr_overruns`` : le nombre maximal d’échantillons mal classés et de dépassements. Aucun échantillon mal classé n’est toléré. Le monophasé n’accepte aucun dépassement ; certains scénarios du triphasé en tolèrent quelques-uns ;
- ``expect isr_max`` et ``expect admux_delay_max`` : des plafonds, placés un peu au-dessus du pire mesuré, sous l’échéance de 1664 cycles. Une modification qui grignote la marge échoue ainsi avant de perdre un échantillon. Le monophasé met les deux dans tous ses ``common.scn``, et un plafond ``admux_delay_max`` plus bas dans les fichiers de carte des builds avec sondes de température ; le triphasé fixe un plafond ``admux_delay_max`` dans le scénario combiné (``scenarios/combo``). Un plafond ne se relève pas pour faire passer une modification : le besoin d’un plafond plus haut est un résultat à signaler.

Les valeurs mesurées (pire durée d’interruption, pire délai d’``ADMUX`` selon le build) changent à chaque modification de l’interruption ; elles ne sont pas recopiées ici. Le ``sim/README.md`` de chaque dépôt les donne, build par build, avec leur explication :

- triphasé : `PVRouter-3-phase, sim/README.md <https://github.com/FredM67/PVRouter-3-phase/blob/dev/sim/README.md>`__ ;
- monophasé : `PVRouter-1-phase, sim/README.md <https://github.com/FredM67/PVRouter-1-phase/blob/dev/sim/README.md>`__.

Le fichier ``docs/performance.md`` du dossier du firmware rassemble aussi les chiffres de l’interruption (`triphasé <https://github.com/FredM67/PVRouter-3-phase/blob/dev/Mk2_3phase_RFdatalog_temp/docs/performance.md>`__, `monophasé <https://github.com/FredM67/PVRouter-1-phase/blob/dev/Mk2_1phase_RFdatalog_temp/docs/performance.md>`__).

Les appels les plus lourds
~~~~~~~~~~~~~~~~~~~~~~~~~~

La plupart des appels se contentent de filtrer et d’accumuler un échantillon. Quelques-uns font davantage, et ce sont eux qui fixent le maximum :

- en **triphasé**, deux sortes d’appels : ceux des passages par zéro (la contribution de la phase au réservoir et, une fois par période de datalog, la copie des valeurs à publier), et l’appel de V1 deux jeux d’échantillons après le passage par zéro montant de V1, qui fait le travail de la période (``processStartNewCycle()`` : décision sur les charges, mise à jour des sorties, bornes du réservoir d’énergie) ;
- en **monophasé**, ce travail de la période est découpé en petites tâches (``CycleTask`` dans ``processing.cpp``), exécutées une par une par les appels du canal CT2 qui suivent le passage par zéro, pour que chaque appel reste court. Sur la carte à afficheur 7 segments, l’appel du canal CT1 rafraîchit aussi l’afficheur.

La marge la plus mince se trouve dans les builds avec sondes de température, quand un créneau 1-Wire retarde un appel : ``check-temp``, ``check-new-temp`` et ``check-combo`` (et leurs variantes) en triphasé ; ``check-seg-temp`` et ``check-new-temp`` en monophasé.

Comparer deux versions du firmware
----------------------------------

Pour juger une modification de l’interruption, on compare la version modifiée à la version de référence (la branche ``dev``), mesurées exactement de la même façon. La méthode que suivent les contributeurs est décrite dans le dépôt (en anglais) : `isr-change, triphasé <https://github.com/FredM67/PVRouter-3-phase/blob/dev/.claude/skills/isr-change/SKILL.md>`__, `isr-change, monophasé <https://github.com/FredM67/PVRouter-1-phase/blob/dev/.claude/skills/isr-change/SKILL.md>`__. Son principe :

1. **Deux arbres de travail**, l’un sur ``dev``, l’autre avec la modification, construits par la même procédure.
2. **La même construction.** ``PVR_SIM_BUILD=1`` d’abord : le firmware affiche une bannière avant de commencer à échantillonner, et la longueur de cette bannière (qui contient le nom de la branche) décale toute la simulation. Puis ``sim/configs/sim_config.sh`` avant *chaque* construction, sans quoi les scénarios échouent pour une raison qui n’a rien à voir avec la modification.
3. **La référence deux fois.** simavr est déterministe : deux exécutions du même firmware doivent donner les mêmes chiffres. Si ce n’est pas le cas, rien n’est comparable.
4. **Les mêmes cibles**, choisies pour couvrir les cas difficiles : toutes les cartes, les relais et les charges distantes (des appels plus longs à chaque période), et les builds avec sondes de température (la marge d’``ADMUX`` la plus mince).
5. **Un tableau par cible**, référence contre modification : durée moyenne et maximale de l’interruption, délai d’``ADMUX`` minimal et maximal, échantillons mal classés, dépassements, occupation mémoire (flash et RAM), résultat des scénarios.

En triphasé, la construction et la série de base ressemblent à ceci (dans WSL ou sous Linux, depuis la racine du dépôt) :

.. code-block:: bash

   export PVR_SIM_BUILD=1
   sh sim/configs/sim_config.sh
   (cd Mk2_3phase_RFdatalog_temp && pio run -e basic)
   make -C sim -j"$(nproc)" check
   git checkout Mk2_3phase_RFdatalog_temp/config.h Mk2_3phase_RFdatalog_temp/version.h

Dans les deux dépôts, ``sim_config.sh`` prend la carte en argument (``OLD`` ou ``NEW`` en triphasé, ``OLD_SEG``, ``OLD_OLED`` ou ``NEW`` en monophasé) ; le monophasé remet ses fichiers de configuration en place après chaque construction. Le ``sim/README.md`` de chaque dépôt donne les commandes de chaque cible, et :ref:`simulateur-reseau` les explique.

La règle de décision est stricte. Une modification est écartée si elle :

- ajoute de la flash ;
- allonge l’appel **le plus lent** (le maximum, pas la moyenne) ;
- rapproche l’écriture d’``ADMUX`` de 128 cycles ou de l’échéance de 1664 cycles ;
- fait échouer un scénario qui passait, ou fait apparaître un avertissement de compilation.

Un gain sur la durée moyenne seule n’est pas recherché : ``loop()`` ne manque pas de temps processeur, alors que c’est l’appel le plus lent qui risque l’échéance. Plusieurs accélérations ont déjà été mesurées puis refusées pour cette raison. Enfin, les deux interruptions sont différentes : une modification mesurée sur un routeur se mesure à nouveau sur l’autre avant d’y être portée.

Les deux routeurs en bref
-------------------------

.. list-table::
   :header-rows: 1

   * -
     - Triphasé
     - Monophasé
   * - Canaux de l’ADC
     - 6 : V1, I1, V2, I2, V3, I3
     - 3 : V, I1 (CT1), I2 (CT2)
   * - Durée d’un jeu d’échantillons
     - 624 µs
     - 312 µs
   * - Jeux par période à 50 Hz (théorie)
     - environ 32
     - environ 64
   * - Canal écrit après la tension (deux pas plus loin)
     - V2 (après V1)
     - I2 (après V)
   * - Travail de la période secteur
     - dans les appels des passages par zéro et dans celui de la décision, deux jeux plus tard
     - réparti sur les appels CT2 suivants
   * - Écriture d’``ADMUX`` tardive dans le rapport
     - délai minuscule ``TOO EARLY`` et échantillons mal classés
     - comptée à part
   * - Plafonds ``isr_max`` / ``admux_delay_max``
     - ``admux_delay_max`` dans le scénario combiné
     - les deux, dans tous les scénarios
   * - Builds à la marge la plus mince
     - ``check-temp``, ``check-new-temp``, ``check-combo``
     - ``check-seg-temp``, ``check-new-temp``

Dans les deux, chaque conversion dure 1664 cycles (104 µs), et ``ADMUX`` s’écrit au moins 128 cycles après le début de la conversion en cours, pour la conversion d’après.
