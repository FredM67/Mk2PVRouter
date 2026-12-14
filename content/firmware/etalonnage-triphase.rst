.. _etalonnage-triphase:

=====================
Étalonnage — Triphasé
=====================

⏱️ **Temps estimé** : 1–2 heures

🔧 **Niveau de difficulté** : Avancé

⚠️ **Niveau de risque** : Élevé (manipulation 230 V sous tension)

.. admonition:: 📋 Prérequis

   Avant de commencer ce chapitre :

   | ☐ Chapitre :ref:`safety-overview` lu et compris
   | ☐ Tests électriques effectués (voir :ref:`tests-electriques`)
   | ☐ Firmware installé et fonctionnel (voir :ref:`logiciel-triphase`)
   | ☐ Routeur alimenté par le secteur
   | ☐ Un appareil de référence : wattmètre, pince wattmétrique ou, avec neutre, affichage du Linky pour l’essai à charge unique
   | ☐ Une forte charge résistive (bouilloire, radiateur, chauffe-eau), qui fonctionne sans passer par le routeur

.. important::
   L’étalonnage est **obligatoire** en triphasé. Avec neutre, le routeur mesure les trois phases. En 3 × 230 V sans neutre, deux voies de mesure suffisent. Dans les deux cas, une erreur sur une voie fausse la puissance totale utilisée pour le routage.

   Les composants électroniques ne sont jamais parfaits : chacun a une tolérance, classiquement de 5 ou 10 %. Étalonner chaque ligne de mesure rend la somme finale la plus juste possible.

.. contents:: Sommaire
    :local:
    :depth: 2

Ce qu’il vous faut
------------------

.. danger::
   **ALERTE SÉCURITÉ**

   Installer les pinces et l’appareil de référence demande de modifier le câblage électrique. Avant toute manipulation, coupez l’alimentation au tableau et vérifiez l’absence effective de tension avec un VAT bipolaire (voir :ref:`installation-finale`). Dans le doute, coupez le disjoncteur principal.

* **Un wattmètre de référence** pour relever la puissance active (W) en même temps que le routeur. Un wattmètre enfichable placé entre la prise et la charge convient pour les essais ci-dessous. En 3 × 230 V sans neutre, il faut deux prises dont les paires de phases sont identifiées (voir :ref:`etalonnage-3x230`).
* **Avec neutre**, l’affichage du Linky peut servir de référence si vous n’avez pas de wattmètre. Il donne la puissance apparente **totale** (VA), avec un rafraîchissement lent. Les VA correspondent aux W pour cet essai avec **une seule charge purement résistive sur une seule phase**, toutes les autres consommations et la production éteintes.
* **Une forte charge résistive** (bouilloire, radiateur, chauffe-eau) : au moins 300 W, car en dessous la correction est imprécise. Un appareil purement résistif, sans ventilateur ni électronique, simplifie grandement l’étalonnage. **Elle doit fonctionner sans passer par le routeur** : le mode étalonnage ne commute rien, donc une charge reliée à une sortie triac du routeur reste éteinte. Branchez une bouilloire ou un radiateur sur une prise, ou faites marcher le chauffe-eau par son propre contacteur, en position forcée.
* **Une consommation constante pendant l’étalonnage** : branchez la charge résistive et débranchez tout le reste, y compris votre ou vos systèmes de production d’électricité.
* **Les pinces installées sur la phase correspondante**, par rapport à l’alimentation du routeur : la pince de la phase **L1** sur la phase branchée au connecteur **L1** du routeur, et ainsi de suite.
* **Le** :ref:`configurateur <configurateur-triphase>`, qui fait le calcul pour vous et réécrit votre ``calibration.h``.
* Votre ``calibration.h`` (celui du dossier du firmware), si vous l’avez déjà modifié : le configurateur peut le charger.

Étalonner avec le configurateur
-------------------------------

Le routeur est étalonné en mode étalonnage : il mesure, sans rien commuter, et affiche ses mesures sur le moniteur série. Le configurateur règle ce mode, calcule les nouvelles valeurs à partir de vos relevés et réécrit ``calibration.h``.

Les valeurs, selon la carte
~~~~~~~~~~~~~~~~~~~~~~~~~~~

Le fichier ``calibration.h`` contient un jeu de valeurs par carte-mère, et le routeur utilise celui de ``PCB_VERSION`` (dans ``config.h``). Le configurateur ne montre et ne corrige que celles de la carte que vous avez choisie dans la page :

.. list-table::
   :header-rows: 1

   * - Carte
     - Puissance (pour le routage)
     - Tension (pour l’affichage)
   * - Ancienne carte triphasée (``PcbVersion::OLD``)
     - ``f_powerCalOldBoard``
     - ``f_voltageCalOldBoard``
   * - Carte universelle 3phaseDiverter (``PcbVersion::NEW``)
     - ``f_powerCalPerAmp``, multipliée par ``f_ctRating``
     - ``f_voltageCalNewBoard``

Seule la puissance compte pour le routage : la tension (``V1``, ``V2``, ``V3``) n’est qu’affichée. ``f_phaseCal``, commune aux deux cartes (correction de phase entre tension et courant, affichée au démarrage), reste à 1 : l’étalonnage ne la modifie pas.

**Carte universelle** : le facteur de puissance est donné par ampère de calibre de sonde, ``f_powerCal`` = ``f_powerCalPerAmp`` × ``f_ctRating``. Les valeurs par défaut découlent de la conception de la carte, corrigée par l’étalonnage d’une première carte : le routeur est en général précis à quelques pour cent avant étalonnage, ce qui ne dispense pas de le faire.

**Ancienne carte** : les valeurs se trouvent uniquement par étalonnage ; 0,05 est un bon départ pour ``f_powerCalOldBoard``.

Dans la suite de ce chapitre, ``f_powerCal`` désigne la valeur de puissance de votre carte : ``f_powerCalOldBoard`` ou ``f_powerCalPerAmp``.

Préparer le routeur
~~~~~~~~~~~~~~~~~~~

#. Ouvrez le :ref:`configurateur <configurateur-triphase>`, choisissez votre carte, puis cochez **« Mode étalonnage »**. La page ne montre plus que ce qui sert à l’étalonnage (vos autres réglages sont conservés).
#. Chargez votre ``calibration.h`` avec **« Charger mon calibration.h »**, ou saisissez les valeurs de puissance (et de tension) avec lesquelles tourne le routeur. Le fichier doit venir de la même version du firmware : un ``calibration.h`` plus ancien, avec un seul ``f_powerCal``, est refusé.
#. **Carte universelle seulement** : vérifiez le **calibre de chaque sonde installée** (``f_ctRating``), en ampères : 50 pour une sonde 50 A / 333 mV. Pour une sonde à sortie courant, utilisez le :ref:`calibre équivalent à 333 mV <calibre-ct-sortie-courant>`. Un calibre se change dans ``calibration.h`` : voir le téléversement ci-dessous.
#. Dans le dossier du firmware, remplacez ``config.h`` par celui que génère le configurateur : il met le routeur en mode étalonnage, avec la sortie série lisible. Si vous avez changé un calibre, remplacez aussi ``calibration.h`` par le fichier du configurateur (après avoir chargé le vôtre), ou copiez la ligne ``f_ctRating`` qu’il donne dans le vôtre. Téléversez ensuite le firmware (le dossier du sketch) sur le routeur, avant les relevés.
#. Ouvrez le moniteur série. Il affiche les trois voies (``P1``, ``P2``, ``P3``) et le total ``P``, toutes les 5 secondes par défaut (``DATALOG_PERIOD_IN_SECONDS`` dans ``config_system.h``, 30 s au plus). Pour chaque relevé, attendez que la charge et les lectures se stabilisent.

Relevés en triphasé avec neutre
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#. Branchez la charge résistive sur une prise de **L1** et mettez-la en marche sans passer par le routeur. L1 désigne la phase raccordée à la borne L1 du routeur.
#. Relevez **au même moment** ``P1`` et la puissance de référence. Saisissez ces deux valeurs en watts dans les champs **Routeur** et **Appareil** de la ligne L1. La tension peut se corriger de la même façon ; elle ne sert qu’à l’affichage.
#. Recommencez sur **L2** avec ``P2``, puis sur **L3** avec ``P3``, une seule charge en service à la fois.

.. _etalonnage-3x230:

Relevés en 3 × 230 V sans neutre
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Dans le :ref:`raccordement sans neutre <raccordement-3x230>`, **A** est la phase de référence raccordée à la borne N du routeur. **B** correspond à L1 et CT1, **C** à L2 et CT2. Pour étalonner chaque voie séparément, utilisez des prises existantes identifiées **A–B** et **A–C**. Si vous ignorez quelles phases alimentent vos prises, faites-les identifier par un électricien.

#. Sur la prise **A–B**, branchez le wattmètre puis la charge résistive. Avec cette seule charge en service et la production arrêtée, CT1 voit tout le courant de la charge et CT2 n’en voit aucun. Saisissez **P1** et les **watts du wattmètre** dans la ligne L1.
#. Déplacez le wattmètre et la même charge sur la prise **A–C**. Cette fois, saisissez **P2** et les **watts du wattmètre** dans la ligne L2.
#. Laissez **vides les champs de relevés de L3** dans le configurateur. Cette entrée est inutilisée ; ses coefficients dans ``calibration.h`` gardent leurs valeurs.

Une charge entre B et C sollicite les deux pinces à la fois. Dans ce cas, comparez au wattmètre uniquement le **total** ``P`` : aucune des deux lectures ``P1`` ou ``P2`` ne représente à elle seule la puissance de la charge.

Appliquer les corrections
~~~~~~~~~~~~~~~~~~~~~~~~~

#. Le configurateur calcule chaque nouvelle valeur (valeur actuelle × appareil / routeur). Si la lecture de la voie étalonnée est négative pendant son essai isolé, vérifiez l’association de la pince à l’entrée tension et son orientation. Corrigez aussi toute charge trop faible ou tout écart suspect avant de continuer.
#. Copiez les lignes données, ou enregistrez les fichiers : votre ``calibration.h`` est réécrit avec les nouvelles valeurs, le reste du fichier intact. Remplacez-le dans le dossier du firmware et téléversez.
#. Cliquez sur **« Nouvelles valeurs téléversées : nouvelle mesure »** : les nouvelles valeurs deviennent les valeurs actuelles et les relevés sont effacés. Refaites une mesure pour vérifier (voir :ref:`la section suivante <etalonnage-triphase-verifier>`).
#. Une fois les mesures vérifiées, décochez **« Mode étalonnage »** dans le configurateur, enregistrez le ``config.h`` généré et téléversez le firmware : le routeur reprend son fonctionnement normal.

Une ligne de mesure comprend TOUS les composants, de la pince jusqu’au convertisseur analogique du microcontrôleur.

.. important::
   Chaque pince doit être marquée pour savoir à quelle ligne elle correspond, et ne jamais être intervertie après l’étalonnage.

.. _etalonnage-triphase-verifier:

Vérifier
--------

Après avoir téléversé les nouvelles valeurs, refaites les essais avec la même charge. Visez un écart inférieur à 2 % par rapport à la référence.

* **Avec neutre**, vérifiez ``P1``, ``P2`` et ``P3`` tour à tour sur la phase chargée.
* **Sans neutre**, vérifiez ``P1`` sur A–B, puis ``P2`` sur A–C. Dans chaque essai, le total ``P`` doit aussi correspondre à la puissance active de la seule charge en service.

Lors de ces essais isolés, si la voie attendue donne une puissance négative ou si c’est une autre voie qui réagit, vérifiez hors tension le sens et le repérage des pinces. En fonctionnement ordinaire sur un réseau sans neutre, une voie peut être négative : c’est la somme qui donne le bilan du réseau.

.. admonition:: ✅ Point de Contrôle Final — Étalonnage Triphasé Complet

   Cochez la ligne de votre réseau, puis les points communs :

   | ☐ **Avec neutre** : L1, L2 et L3 validées séparément, CT1 à CT3 marqués
   | ☐ **Sans neutre** : L1 et L2 validées séparément, CT1 et CT2 marqués, relevés de L3 laissés vides
   | ☐ Pour votre configuration, le total ``P`` concorde avec la puissance active de référence
   | ☐ « Mode étalonnage » décoché et ``config.h`` téléversé à nouveau
   | ☐ Documentation finale complète et conservée en lieu sûr

   ⚠️ **CRITIQUE : Ne JAMAIS intervertir les CTs après étalonnage** ⚠️

.. _etalonnage-triphase-aller-plus-loin:

Pour aller plus loin
--------------------

Le configurateur applique une formule simple, que vous pouvez appliquer à la main : sans lui, ou pour comprendre ce qu’il fait. Les méthodes ci-dessous donnent la référence autrement (compteur, appareil annexe) et se terminent par la recherche de la bonne valeur du premier coup. Le filtre de sonde de ``calibration.h`` (``lpf_gain`` et ``alpha``) ne fait pas partie de l’étalonnage : pour savoir si votre sonde en a besoin, voir :ref:`enregistreur-ct`.

La formule de correction
~~~~~~~~~~~~~~~~~~~~~~~~

.. math::

   f_{powerCal} = f_{powerCal_{initial}} * \frac{P_{\text{référence}}}{P_{routeur}}

Où :math:`f_{powerCal_{initial}}` est la valeur actuelle (celle du sketch téléversé), :math:`P_{\text{référence}}` la puissance de l’appareil de référence et :math:`P_{routeur}` celle affichée par le routeur.

Le routeur pour cette méthode doit être en sortie lisible : ``SERIAL_OUTPUT_TYPE`` à ``SerialOutputType::HumanReadable`` dans ``config.h`` (le ``config.h`` fourni est en mode ``IoT``), et en mode étalonnage : ``CALIBRATION_MODE`` à ``true``, pour que le routeur ne commute plus aucune charge (remettez-le à ``false`` ensuite). Le mode étalonnage du :ref:`configurateur <configurateur-triphase>` le fait pour vous.

L’affichage dans le Moniteur Série se présente comme ceci : ::

    1797.67, P:-21, P1:368, P2:-113, P3:-276, V1:233.24, V2:233.82, V3:233.84, (minSampleSets/MC 32, #ofSampleSets 8014)
    1793.61, P:-18, P1:367, P2:-110, P3:-275, V1:233.46, V2:233.93, V3:233.99, (minSampleSets/MC 32, #ofSampleSets 8013)
    1780.56, P:-18, P1:374, P2:-116, P3:-276, V1:233.09, V2:233.53, V3:233.67, (minSampleSets/MC 32, #ofSampleSets 8014)
    1804.21, P:-24, P1:371, P2:-118, P3:-277, V1:233.04, V2:233.48, V3:233.55, (minSampleSets/MC 32, #ofSampleSets 8015)

``P1``, ``P2`` et ``P3`` sont les lectures des trois voies moyennées sur la période d’envoi (5 secondes par défaut). ``P`` est la puissance totale moyennée sur la même période.

**Sans neutre**, utilisez les deux :ref:`relevés sur A–B et A–C <etalonnage-3x230>` avec la formule ci-dessus. Corrigez uniquement les deux premières valeurs du tableau de puissance dans ``calibration.h``, téléversez, puis faites la :ref:`vérification sans neutre <etalonnage-triphase-verifier>`.

Avec le compteur de distribution (réseau avec neutre)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Cette méthode ne nécessite aucun appareil de mesure, mais n’est pas la plus rapide à réaliser.

À l’aide de l’affichage du compteur
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Il est possible également de relever la consommation affichée par le compteur sur la phase en cours d’étalonnage.
Il faudra alors faire correspondre la puissance affichée par le routeur dans le moniteur série avec celle affichée par le compteur.
D’où l’intérêt de ne pas avoir d’appareils qui vont se mettre en route sporadiquement (réfrigérateur…).

.. admonition:: ✅ Point de Contrôle — Étalonnage Méthode Compteur

   Après avoir étalonné les 3 phases avec le compteur, vérifiez :

   | ☐ **f_powerCal trouvé pour CHAQUE phase** (L1, L2, L3)
   | ☐ Valeur de chaque phase synchronisée avec compteur
   | ☐ **Chaque CT marqué** avec son numéro de phase correspondant
   | ☐ Documentation complète : valeur de puissance de chaque phase (et, carte universelle, calibre de chaque sonde)
   | ☐ Test de vérification sur les 3 phases (somme = puissance totale compteur)

Avec un appareil de mesure annexe (réseau avec neutre)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Cette méthode nécessite un appareil de mesure, tel qu’un wattmètre, un compteur d’énergie portable, ou un autre dispositif de mesure de puissance.

Appareils de mesure possibles
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

* **Wattmètre portable** :

  - Affiche directement la puissance consommée en watts.
  - Idéal pour des mesures instantanées.

* **Compteur d’énergie portable** :

  - Permet de mesurer la consommation d’énergie sur une période donnée (kWh).
  - Utile pour des mesures prolongées.

* **Multimètre avec fonction wattmètre** :

  - Polyvalent, peut également mesurer la tension et le courant.
  - Peut nécessiter des calculs manuels pour obtenir la puissance (P = U × I).

* **Compteur d’énergie triphasé** :

  - Permet de mesurer directement les trois phases sans déplacer l’appareil.
  - Idéal pour des installations triphasées complexes.

Étapes pour l’étalonnage
^^^^^^^^^^^^^^^^^^^^^^^^

#. **Préparation** :

   - Coupez l’alimentation électrique au tableau pour garantir la sécurité.
   - Installez l’appareil de mesure sur la phase correspondante (par exemple, **L1**).
   - Connectez la pince ampèremétrique du routeur à la même phase.

#. **Mesure de la puissance** :

   - Rétablissez l’alimentation électrique.
   - Allumez un appareil purement résistif (par exemple, un radiateur ou une bouilloire).
   - Relevez la puissance affichée par l’appareil de mesure.

#. **Ajustement de** ``f_powerCal`` :

   - Comparez la puissance mesurée par l’appareil avec celle affichée dans le moniteur série.
   - Utilisez la formule de correction ci-dessus pour ajuster la valeur de ``f_powerCal``.

#. **Validation** :

   - Téléversez le sketch mis à jour sur le routeur.
   - Vérifiez que la puissance affichée par le routeur correspond à celle mesurée par l’appareil.
   - Répétez l’opération pour chaque phase (**L1**, **L2**, **L3**).

.. attention::
   La phase doit correspondre. Si vous étalonnez la phase **L1**, la charge DOIT être branchée sur **L1** et la pince du routeur DOIT être celle qui correspond à la phase **L1**.

Chauffe-eau triphasé
^^^^^^^^^^^^^^^^^^^^

Si vous utilisez un chauffe-eau triphasé comme appareil d’étalonnage, suivez ces étapes spécifiques :

* Branchez l’appareil de mesure sur une phase du chauffe-eau ainsi que la pince du routeur correspondante.
* Si l’appareil de mesure est triphasé, il n’est pas nécessaire de le déplacer de phase en phase. Sinon, déplacez-le sur chaque phase pour effectuer les mesures.
* Relevez les valeurs de puissance pour chaque phase et ajustez ``f_powerCal`` en conséquence.

| Exemple : supposons que le compteur/wattmètre affiche **2250**, et que le log du routeur affiche **2000**.
| On aura alors :

.. math::

   f_{powerCal} = 0.05000 * {2250 \over 2000} = 0.05625

| Répétez l’opération pour chaque phase. Une ligne de mesure comprend TOUS les composants en partant de la pince jusqu’au convertisseur analogique du microcontrôleur.

.. important::
   Chaque pince devra être marquée pour savoir à quelle ligne elle correspond.

Comment trouver le bon ``f_powerCal`` du premier coup
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Pour calculer une correction, relevez la valeur de la voie dans le fichier ``calibration.h`` utilisé pour le **dernier téléversement**. Les extraits ci-dessous illustrent les valeurs fournies.

Ancienne carte :

.. code-block:: cpp

   inline constexpr float f_powerCalOldBoard[NO_OF_PHASES]{ 0.05000F, 0.05000F, 0.05000F };

Carte universelle, avec les valeurs par défaut et le calibre de vos sondes :

.. code-block:: cpp

   inline constexpr float f_ctRating[NO_OF_PHASES]{ 50.0F, 50.0F, 50.0F };
   inline constexpr float f_powerCalPerAmp[NO_OF_PHASES]{ 0.0029588F, 0.0029588F, 0.0029588F };

L’exemple ci-dessous part de l’ancienne carte (0,05) ; avec la carte universelle, le calcul est le même à partir de ``f_powerCalPerAmp``.

| Supposons que le compteur affiche **2250**, et que le log du routeur affiche **2000**.
| On aura alors :

.. math::

   f_{powerCal} = 0.05000 * {2250 \over 2000} = 0.05625

.. note::
   La valeur ``0.05000`` dans la formule correspond à la valeur inscrite dans le sketch téléversé.
   Si le sketch contient une autre valeur, il conviendra alors d’adapter la formule en conséquence.

.. hint::
   Après avoir calculé le ``f_powerCal`` de la phase en cours d’étalonnage et saisi sa valeur dans le sketch, il peut être judicieux de téléverser à nouveau sur le routeur et de s’assurer que la valeur affichée dans le log correspond bien à celle du compteur.

Répétez le calcul pour chaque voie utilisée : trois avec neutre, deux sans neutre.

.. important::
   Chaque pince devra alors être marquée pour savoir à quelle ligne elle correspond.

.. |br| raw:: html

  <br/>
