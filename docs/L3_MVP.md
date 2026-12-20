**Equip:** Ricardo Christmann (NIU: 1798330) i Martí Carreras Serra (NIU: 1792315)  
**Repositori:** https://github.com/mcs54/fes-projecte-final/.
### 1. Versió beta executable i flux principal funcional

El projecte ja compta amb una versió beta que funciona de principi a fi: llegeix la configuració d'un fitxer extern, carrega un àudio, li afegeix soroll, el neteja amb un filtre, guarda els nous àudios (amb soroll i el recuperat) i mostra per pantalla com de bé ha anat la recuperació del audio original.

Els canvis fets fins ara s'han organitzat en cuatre Pull Requests (PR), on es pot veure la informació rellevant dels canvis en les respectives descripcions:

- **Estructura bàsica del projecte** ([PR](https://github.com/mcs54/fes-projecte-final/pull/1)).
- **Nucli del processament de senyals** ([PR](https://github.com/mcs54/fes-projecte-final/pull/2)).
- **Gestor de configuració JSON** ([PR](https://github.com/mcs54/fes-projecte-final/pull/3)).
- **Càlcul i visualització de mètriques** ([PR](https://github.com/mcs54/fes-projecte-final/pull/4)).

### 2. Proves inicials

- **Revisió del processament de senyals**: S'ha validat que `make run` executa el programa de principi a fi, generant l'àudio amb soroll (`data/output/noisy.wav`) i l'àudio recuperat/filtrat (`data/output/recovered.wav`). Es poden escoltar ambdos àudios i notar les diferències (notem que la configuració utilitzada afecta considerablement a la qualitat del resultat).
- **Revisió de la configuració:** S'ha comprovat que el programa detecta correctament si falten dades al fitxer `.json`, si algun valor no és del tipus que toca o si està fora dels límits permesos, evitant que el programa falli inesperadament.
- **Revisió dels càlculs:** S'han repassat les comprovacions de les mètriques per assegurar que només es comparen àudios amb la mateixa llargada i format abans de calcular el resultat.

### 3. Feina pendent

- **Menú interactiu per terminal (cli):** Crear un menú perquè l'usuari pugui escollir entre executar una simulació, reproduir els àudios (l'original, el sorollós o el recuperat), visualitzar les mètriques de la darrera simulació o sortir del programa.
- **Flux d'execució de la simulació:** Dins de l'opció d'executar la simulació, hi ha dues opcions:
    - **Usar la configuració actual:** mostrar-la per pantalla i comprovar si la ruta de l'àudio és vàlida. Si no ho és, demanar gravar-ne un o posar-ne una ruta vàlida i preguntar si es vol guardar a la configuració abans d'executar.
    - **Usar una configuració nova:** demanar pas a pas la ruta de l'àudio (o gravar-lo), el nivell de qualitat (SNR), la freqüència de tall (deixant-ho en blanc per calcular-ho automàticament) i el llindar d'energia (99,5% per defecte).
- **Guardar els resultats en un fitxer CSV:** A més de mostrar les mètriques per pantalla, desar-les automàticament en un fitxer `metrics.csv` per tenir-ne un registre (també serveix per poder visualitzar les mètriques de la darrera simulació a partir del menú).
- **Tests unitaris:** afegir tests/proves automatitzades per verificar el funcionament de cada component (càrrega de àudios, gestió de configuració, etc.).

#### Diagrama de flux del menú previst per executar una simulació

![flux diagram of simulation menu flow](images/flux_diagram_sim_flow.png)
