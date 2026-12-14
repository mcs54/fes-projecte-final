**Projecte:** Simulador de Transmissió i Filtratge de Senyals d’Àudio amb Soroll  
**Equip:** Ricardo Christmann (NIU: 1798330) i Martí Carreras Serra (NIU: 1792315)  
**Repositori:** https://github.com/mcs54/fes-projecte-final/.

**Una versió molt inicial de l'MVP es troba a la branch [`proof-of-concept`](https://github.com/mcs54/fes-projecte-final/tree/proof-of-concept).**

## 1. Justificació de canvis respecte del Lliurament 1

Es manté l'abast i l'objectiu definits al Lliurament 1 per a la fase d'MVP. S'incorporen dos matisos de disseny sorgits durant la implementació de la "proof of concept":

* **Normalització interna a `float32`:** Les mostres capturades d'un àudio `.wav` amb `scipy.io.wavfile` es converteixen a `float32` per garantir consistència en els càlculs de potència i en l'escriptura de fitxers d'àudio.
* **Reproducció directa d'àudio al menú Post-MVP:** Aprofitant que `sounddevice` ja forma part de les dependències previstes per a la captura per micròfon, s'amplia l'abast del menú interactiu Post-MVP per incloure la reproducció directa dels senyals (original, amb soroll i recuperat) des del terminal. Aquesta és una addició senzilla que millora considerablement l'experiència de l'usuari.

## 2. Requisits de l'MVP

### 2.1. Requisits Funcionals

* **Càrrega de configuració:** El sistema ha de llegir els paràmetres d'execució des d'un fitxer `simulation_config.json` (ruta del fitxer `.wav`, SNR objectiu en dB, mode de freqüència de tall i llindar d'energia).
* **Lectura d'àudio mono:** El sistema ha de carregar un fitxer `.wav` d'un sol canal (mono), validar que no sigui multi-canal i convertir les mostres a un format numèric uniforme (`float32`).
* **Estimació automàtica de freqüència de tall:** Quan el mode de tall sigui automàtic, el sistema ha de calcular l'espectre del senyal original i estimar la freqüència de tall que concentra el percentatge d'energia configurat (per defecte, $99{,}5\%$).
* **Simulació de canal AWGN:** El sistema ha de generar soroll blanc gaussià additiu (WGN) ajustat a la SNR especificada i sumar-lo al senyal original.
* **Filtratge passabaix ideal:** El sistema ha de filtrar el senyal sorollós en el domini freqüencial eliminant totes les components per sobre de la freqüència de tall (manual o estimada).
* **Càlcul de mètriques d'error:** El sistema ha de calcular l'error quadràtic mitjà (MSE) del senyal amb soroll i del senyal recuperat respecte al senyal original.
* **Exportació i visualització:** El sistema ha d'exportar els fitxers `noisy_audio.wav` i `recovered_audio.wav` i mostrar per terminal la freqüència de tall aplicada i les mètriques MSE obtingudes.

> [!pagebreak]

### 2.2. Requisits No Funcionals

* **Arquitectura modular i POO:** El codi s'ha d'estructurar en mòduls separats (`main.py`, `dsp.py`, `config_manager.py`) i encapsular la lògica de processament en les classes `AudioSignal`, `Channel` i `Filter`.
* **Dependències estàndard:** L'MVP ha d'utilitzar Python amb `numpy` i `scipy.io.wavfile` per al càlcul científic i la gestió d'àudio.
* **Validació bàsica d'errors:** El sistema ha de comprovar que la freqüència de tall compleixi el límit de Nyquist ($f_c < f_s / 2$) i rebutjar fitxers estèreo/multi-canal amb un missatge clar.
* **Reproductibilitat:** Ha de ser possible repetir o variar experiments modificant únicament `simulation_config.json`, sense alterar el codi font.

## 3. Disseny Inicial i Arquitectura

L'arquitectura de l'MVP segueix un patró modular basat en la separació de responsabilitats: la configuració queda aïllada del processament de senyal (DSP), i un punt d'entrada únic orquestra el flux de dades.

```mermaid
%%{init: {'themeVariables': {'fontSize': '13px'}, 'flowchart': {'nodeSpacing': 18 'rankSpacing': 28, 'padding': 6}}}%%
flowchart LR
    CFG[("config.json")] --> CM["config_manager.py"] --> MAIN["main.py"]
    WAV[(".wav mono")] --> AS

    subgraph DSP ["dsp.py"]
        direction LR
        AS["AudioSignal<br/>x[n]"] --> CH["Channel<br/>y[n]"] --> FL["Filter<br/>x̂[n]"]
        AS -.-> MSE["compute_mse()"]
        CH -.-> MSE
        FL -.-> MSE
    end

    MAIN --> AS
    CH --> NOISY[("noisy_audio.wav")]
    FL --> REC[("recovered_audio.wav")]
    MSE --> OUT["stdout<br/>(f_c, MSE)"]
```

Aquesta estructura permet provar cada classe de `dsp.py` de manera independent i facilita incorporar a la fase Post-MVP el menú interactiu de terminal (incloent-hi la configuració manual opcional i la reproducció dels senyals), la captura amb `sounddevice` i l'exportació a CSV (`metrics.py`) sense modificar el nucli matemàtic.

## 4. Especificació d'Entrades i Sortides

| Tipus       | Element                | Format / Tipus                    | Descripció                                                                                                                                                             |
| :---------- | :--------------------- | :-------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Entrada** | Fitxer d'àudio         | `.wav` (mono)                     | Senyal acústic original $x[n]$ i freqüència de mostreig $f_s$ (Hz).                                                                                                    |
| **Entrada** | Fitxer de configuració | `simulation_config.json`          | Conté `input_path` (`str`), `snr_db` (`float`), `cutoff_mode` (`"auto"` \| `"manual"`), `cutoff_hz` (`float` \| `null`), `energy_threshold` (`float`, p. ex. `0.995`). |
| **Sortida** | Àudio amb soroll       | `noisy_audio.wav` (`float32`)     | Senyal resultant de la transmissió pel canal AWGN.                                                                                                                     |
| **Sortida** | Àudio recuperat        | `recovered_audio.wav` (`float32`) | Senyal filtrat en el domini freqüencial.                                                                                                                               |
| **Sortida** | Resum de mètriques     | Text per terminal (`stdout`)      | Freqüència de tall aplicada ($f_c$), MSE abans del filtratge, MSE després del filtratge i percentatge de reducció d'error.                                             |

## 5. Algoritmes Principals

1. **Estimació de la freqüència de tall per energia acumulada:**
   * Es calcula la transformada de Fourier real del senyal original: $X[k] = \text{rfft}(x[n])$.
   * S'obté l'espectre d'energia $E[k] = |X[k]|^2$ (el factor $1/N$ es cancel·la en calcular proporcions) i la suma acumulada $C[k] = \sum_{i=0}^{k} E[i]$.
   * Es busca mitjançant `np.searchsorted` el primer índex $k^*$ tal que $C[k^*] \ge \tau \cdot C_{\text{total}}$ (amb $\tau = 0{,}995$ per defecte) i es mapeja a la seva freqüència corresponent amb `np.fft.rfftfreq`.

2. **Simulació de canal AWGN:**
   * Es calcula la potència mitjana del senyal: $$P_s = \frac{1}{N}\sum_{n=0}^{N-1} x[n]^2$$
   * A partir de $\text{SNR}_{\text{dB}} = 10 \log_{10}(P_s / P_n)$, s'aïlla la potència de soroll requerida: $$P_n = \frac{P_s}{10^{\text{SNR}_{\text{dB}}/10}}$$
   * Es genera el vector de soroll gaussià $w[n] \sim \mathcal{N}(0, P_n)$ amb [`np.random.normal`](https://numpy.org/doc/stable/reference/random/generated/numpy.random.normal.html#numpy.random.normal) i s'obté el senyal transmès $y[n] = x[n] + w[n]$.

3. **Filtratge passabaix ideal en freqüència:**
   * Es transforma el senyal sorollós al domini freqüencial: $Y[k] = \text{rfft}(y[n])$.
   * S'aplica un puls rectangular ideal limitat per la freqüència de tall $f_c$: $$H[k] = \begin{cases} 1 & \text{si } f[k] \le f_c \\ 0 & \text{si } f[k] > f_c \end{cases}$$
   * Es reconstrueix el senyal temporal amb $\hat{x}[n] = \text{irfft}(Y[k] \cdot H[k], n=N)$ i es converteix a `float32`.  
   *(Nota: degut al tall abrupte en freqüència, aquest filtre pot introduir lleugers artefactes d'oscil·lació pel [fenomen de Gibbs](https://es.wikipedia.org/wiki/Fen%C3%B3meno_de_Gibbs)).*

4. **Càlcul de mètriques d'error (MSE):**
   * S'avalua la distorsió tant del senyal sorollós com del recuperat respecte a l'original: $$\text{MSE}(x, \hat{x}) = \frac{1}{N}\sum_{n=0}^{N-1} (x[n] - \hat{x}[n])^2$$

> [!pagebreak]

## 6. Mòduls i Classes Previstos

### `config_manager.py`
* **`load_config(path: str) -> dict`**: Llegeix `simulation_config.json`, comprova la presència de les claus obligatòries i valida tipus bàsics (com ara que `energy_threshold` estigui entre $0$ i $1$).
* **`save_config(config: dict, path: str) -> None`**: Desa un diccionari de paràmetres en format JSON a `simulation_config.json` (preparada per donar suport a la configuració manual del Post-MVP).

### `dsp.py`
* **Classe `AudioSignal`**
  * *Atributs:* `samples: np.ndarray` (`float32`), `sample_rate: int`.
  * *Mètodes (MVP):*
    * `load_wav(cls, path: str) -> AudioSignal`: Carrega un `.wav`, rebutja àudio multi-canal (`ndim > 1`) i normalitza les mostres a `float32`.
    * `save_wav(self, path: str) -> None`: Exporta `samples` i `sample_rate` a un fitxer `.wav`.
    * `power(self) -> float`: Retorna la potència mitjana $P_s$.
  * *Mètode previst (Post-MVP):*
    * `play(self) -> None`: Reprodueix el senyal mitjançant `sounddevice`.
* **Classe `Channel`**
  * *Atributs:* `snr_db: float`.
  * *Mètodes:*
    * `transmit(self, signal: AudioSignal) -> AudioSignal`: Calcula $P_n$, genera el soroll AWGN i retorna un nou objecte `AudioSignal` amb el senyal degradat.
* **Classe `Filter`**
  * *Atributs:* `cutoff_hz: float | None`, `energy_threshold: float`.
  * *Mètodes:*
    * `estimate_cutoff(self, signal: AudioSignal) -> float`: Calcula la freqüència de tall recomanada a partir de l'energia acumulada.
    * `apply_lowpass(self, signal: AudioSignal, cutoff_hz: float) -> AudioSignal`: Valida el límit de Nyquist ($f_c < f_s / 2$) i aplica el filtre passabaix ideal amb `rfft`/`irfft`.
* **Funció `compute_mse(original: AudioSignal, processed: AudioSignal) -> float`**
  * Calcula el MSE entre dos senyals de la mateixa longitud *(prevista dins `dsp.py` per a l'MVP i extraïble a `metrics.py` a la fase Post-MVP)*.

### `main.py`
* Punt d'entrada de l'aplicació. A l'MVP carrega `simulation_config.json`, instancia `AudioSignal`, `Channel` i `Filter`, executa el flux complet, desa `noisy_audio.wav` i `recovered_audio.wav`, i imprimeix els resultats per terminal.
* A la fase Post-MVP incorporarà un menú interactiu que farà opcional el fitxer de configuració (si no existeix, demana els paràmetres i els desa; si existeix, permet triar entre carregar-lo o introduir valors manualment amb l'opció de sobreescriure'l) i permetrà reproduir directament qualsevol dels tres senyals (original, sorollós, recuperat), llançar una nova simulació o sortir.

## 7. Estat del Projecte

* **Completat:**
  * Creació del repositori Git (`mcs54/fes-projecte-final`) i definició de dependències (`requirements.txt` amb `numpy`, `scipy` i `sounddevice`).
  * Implementació d'una prova de concepte funcional a la branca `proof-of-concept` (un únic script que valida la cadena completa: estimació de tall al $99{,}5\%$ d'energia, injecció d'AWGN, filtratge `rfft`/`irfft` i generació de fitxers `.wav`).
* **En curs:**
  * Reescriure la prova de concepte cap a l'arquitectura modular POO (`dsp.py`, `config_manager.py`, `main.py`) a la branca `main`.
* **Pendent per tancar l'MVP:**
  * Implementar la càrrega de `.wav` amb validació de canal mono i límit de Nyquist.
  * Integrar la lectura de paràmetres des de `simulation_config.json` i la funció `save_config()`.
  * Afegir el càlcul i la impressió del MSE abans i després del filtratge, i realitzar proves amb diferents fitxers `.wav` i nivells de SNR.
* **Previst per a la fase Post-MVP:**
  * Afegir el menú interactiu per terminal amb configuració manual opcional (i sobreescriptura de `simulation_config.json`), reproducció directa dels àudios (`AudioSignal.play()`), opcions per repetir simulacions i gestió completa d'errors.
  * Integrar la captura d'àudio per micròfon amb `sounddevice`, l'exportació d'històric a `simulation_history.csv` (`metrics.py`) i els tests unitaris.