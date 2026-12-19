.. _tests-electriques:

==================
Tests électriques
==================

⏱️ **Temps estimé** : 30–45 minutes

🔧 **Niveau de difficulté** : Intermédiaire

.. admonition:: 📋 Prérequis

   Avant de commencer ce chapitre :

   | ☐ Chapitre :ref:`safety-overview` lu et compris
   | ☐ Assemblage de la carte terminé (voir :ref:`assemblage-carte-mere`)
   | ☐ Support IC1 **vide** (ATmega328P PAS encore inséré)
   | ☐ Multimètre disponible (voltmètre et ohmmètre)
   | ☐ Câble secteur de test disponible

À ce stade, tous les composants traversants ont été soudés sur la carte-mère.

| Avant de passer aux tests, il est crucial d’effectuer une dernière vérification de chaque point de soudure.
| Assurez-vous que toutes les soudures sont propres, sans court-circuit, et que tous les composants sont correctement positionnés, qu’il ne reste pas de morceaux de pattes coupées.

Test de continuité (hors tension)
----------------------------------

Avant toute mise sous tension, effectuez les vérifications suivantes au multimètre en mode **ohmmètre/continuité** :

#. **Vérifiez l’absence de court-circuit** entre les rails d’alimentation :

   ☐ +5 V ↔ GND (points de test **+5V** et **GND**) : doit être **circuit ouvert** (pas de continuité)

   ☐ +3,3 V ↔ GND (points de test **+3.3V** et **GND**) : doit être **circuit ouvert** (pas de continuité)

   Un bip bref au moment du contact est normal : les condensateurs de filtrage (dont C3, 220 µF, sur le +5 V) se chargent. Un bip continu indique un court-circuit.

#. **Vérifiez le cavalier V sel.** (position d’usine 3,3 V) :

   ☐ Continuité entre la pastille **centre** et la pastille **1 (3,3 V, côté « 3V3 Reg. »)**

   ☐ **Pas de continuité** entre la pastille **centre** et la pastille **3 (5 V)** — un court-circuit ici détruirait le régulateur LDO, le module RF et/ou le module mk2Wifi

#. **Vérifiez les fusibles** (si soudés) :

   ☐ Continuité à travers chaque fusible (FS0, FS1, FS2 en triphasé, FS3 en triphasé avec neutre)

Premier test sous tension
--------------------------

.. danger::
   **TENSION SECTEUR 230 V — DANGER DE MORT**

   Ce test nécessite la connexion au secteur. Prenez toutes les précautions nécessaires :

   - Disjoncteur facilement accessible, circuit protégé par un différentiel 30 mA
   - Carte posée sur une surface isolante et sèche
   - Aucun contact avec la carte sous tension : tenez les pointes de touche par leur partie isolée, d’une seule main si possible, et ne touchez jamais les pastilles côté secteur

.. warning::
   Le support IC1 doit être **VIDE** (pas d’ATmega328P) pendant ce test. L’insertion du microcontrôleur se fait après validation de l’alimentation.

#. **Connectez le câble secteur** au connecteur secteur (selon votre configuration)
#. **Mettez sous tension** via le disjoncteur

Test du rail +5 V
~~~~~~~~~~~~~~~~~~~

#. Réglez le multimètre en mode **voltmètre DC** (tension continue)
#. Mesurez la tension entre les points de test marqués **+5V** et **GND** sur le :term:`PCB`
#. **Valeur attendue** : **5,0 V ± 0,2 V**

   ✅ Si la tension est correcte, le module d’alimentation PS1 (MPC10-5) fonctionne

   ❌ Si la tension est absente ou très différente :

   - Vérifiez les fusibles (FS0, FS1)
   - Vérifiez les soudures du module PS1

Test du rail +3,3 V
~~~~~~~~~~~~~~~~~~~~~

#. Mesurez la tension entre les points de test marqués **+3.3V** et **GND** sur le :term:`PCB`
#. **Valeur attendue** : **3,3 V ± 0,1 V**

   ✅ Si la tension est correcte, le régulateur :term:`LDO` U1 (AP7361C-33E) fonctionne

   ❌ Si la tension est absente, vérifiez le rail +5 V d’abord

#. Mesurez aussi entre le point de test **VCC** (alimentation de l’ATmega328P, après le cavalier V sel.) et **GND** : **3,3 V**. Si vous lisez 5 V, coupez immédiatement : V sel. est mal ponté (voir :ref:`cavaliers`).

#. **Vérifiez la LED « ON »** (en haut à gauche de la carte) : elle doit être allumée, confirmant que le rail +3,3 V est actif

#. **Laissez la carte sous tension** environ 1 minute, sans la toucher

#. **Coupez l’alimentation secteur** et attendez 1 minute avant toute manipulation

#. **Vérifiez du bout du doigt**, hors tension, qu’aucun composant n’est chaud

.. note::
   La tension de référence VREF (1,1 V, tamponnée par l’amplificateur opérationnel LMV321A, point de test **VREF**) ne peut être vérifiée qu’après insertion de l’ATmega328P **et** exécution du firmware. C’est le firmware qui active la référence interne 1,1 V du microcontrôleur. Ce test sera effectué lors de la phase :ref:`logiciel-monophase` ou :ref:`logiciel-triphase`.

Insertion de l’ATmega328P
--------------------------

.. danger::
   **COUPEZ L’ALIMENTATION SECTEUR** avant d’insérer le microcontrôleur.

.. warning::
   ⚠️ **ATTENTION** : Si l’ATmega328P est inséré à l’envers et la carte mise sous tension, le microcontrôleur sera **irrémédiablement détruit**.

#. Repérez l’**encoche** (ou le point) sur l’ATmega328P qui indique la broche 1
#. Alignez cette encoche avec celle du support IC1 et le repère sur le :term:`PCB`
#. Les broches peuvent nécessiter un léger pliage vers l’intérieur pour entrer dans le support. Utilisez une surface plane et anti-statique pour les ajuster délicatement.
#. Insérez le microcontrôleur dans le support en vérifiant qu’aucune broche ne se plie sous le composant

.. hint::
   **Pour retirer l’ATmega328P** (remplacement, essai d’une autre puce) : coupez l’alimentation secteur et retirez le module :term:`mk2Wifi` s’il est en place. Glissez un petit tournevis plat sous une extrémité du microcontrôleur, entre la puce et le support, et soulevez-la de un ou deux millimètres. Faites de même à l’autre extrémité, puis alternez jusqu’à ce que la puce sorte. Soulever un seul côté plie les broches de l’autre. Les barrettes mâles TRIG_EXT et UART_EXT laissent la place de passer le tournevis. Au remontage, l’encoche de la puce doit être du même côté que celle du support.

.. admonition:: ✅ Point de Contrôle — Tests Électriques

   Avant de passer au firmware, vérifiez :

   | ☐ **Rail +5 V** : 5,0 V ± 0,2 V ✅
   | ☐ **Rail +3,3 V** : 3,3 V ± 0,1 V ✅
   | ☐ **VCC** : 3,3 V (et non 5 V) ✅
   | ☐ **Pas de composant chaud** après 1 minute de fonctionnement
   | ☐ **ATmega328P inséré** correctement (encoche alignée)
   | ☐ **Aucune broche pliée** sous le microcontrôleur

.. |br| raw:: html

  <br/>
