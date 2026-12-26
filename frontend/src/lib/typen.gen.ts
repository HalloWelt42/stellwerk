// Erzeugt aus den Pydantic-Modellen des Stellwerks (npm run typen). Nicht von Hand ändern.

/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Art".
 */
export type Art = 'nativ' | 'docker';
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "AppZustand".
 */
export type AppZustand = 'aus' | 'startet' | 'laeuft' | 'teilweise' | 'stoppt' | 'gestoert';
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Soll".
 */
export type Soll = 'laeuft' | 'aus';
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Zustand".
 */
export type Zustand = 'aus' | 'startet' | 'laeuft' | 'stoppt' | 'gestoert';
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "TeilArt".
 */
export type TeilArt = 'stellwerk' | 'container' | 'systemd' | 'launchd' | 'zeitplan' | 'starter' | 'programm';

export interface Stellwerk {
  Stand?: Stand;
  HausStand?: HausStand;
  Fassung?: Fassung;
  Ergebnis?: Ergebnis;
  Protokollauszug?: Protokollauszug;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Stand".
 */
export interface Stand {
  version: string;
  rechner: string;
  zeit: number;
  ordner: string;
  einstellungen: Einstellungen;
  apps: AppAnsicht[];
  docker: DockerAnsicht | null;
  ladefehler: Ladefehler[];
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Einstellungen".
 */
export interface Einstellungen {
  /**
   * Anzeigename des Rechners; sonst der Rechnername
   */
  name: string | null;
  oberflaeche: Oberflaeche;
  messung: Messung;
  neustart: Neustartregeln;
  docker: DockerLaufzeit;
  nutzt: NutztPruefung;
  platte: Plattenmessung;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Oberflaeche".
 */
export interface Oberflaeche {
  /**
   * nur dieser Rechner; 0.0.0.0 öffnet die Oberfläche fürs Netz
   */
  adresse: string;
  port: number;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Messung".
 */
export interface Messung {
  /**
   * Abstand der Prüfung und Messung der Teile
   */
  takt_s: number;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Neustartregeln".
 */
export interface Neustartregeln {
  /**
   * Pausen vor dem 1., 2., 3. Neustart nach einem Absturz
   *
   * @minItems 1
   */
  pausen_s: [number, ...number[]];
  /**
   * Zeitraum, in dem Abstürze gezählt werden
   */
  fenster_s: number;
  /**
   * mehr Abstürze im Zeitraum: der Dienst bleibt aus
   */
  im_fenster: number;
}
/**
 * Die Container-Laufzeit. Keine Webapp, sondern was Docker-Teile brauchen: das Stellwerk startet sie, wenn ein
 * Docker-Teil startet, und hält sie nur von Hand an, wenn kein Docker-Teil mehr läuft.
 *
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "DockerLaufzeit".
 */
export interface DockerLaufzeit {
  /**
   * @minItems 1
   */
  befehl: [string, ...string[]];
  /**
   * @minItems 1
   */
  pruefbefehl: [string, ...string[]];
  /**
   * @minItems 1
   */
  anhaltebefehl: [string, ...string[]];
  /**
   * Prozesse, deren Speicher zählt (die virtuelle Maschine)
   */
  prozessmuster: string | null;
  speicher_gb: number;
  startzeit_s: number;
  anhaltezeit_s: number;
  pfad: string;
}
/**
 * Prüfung der äußeren Abhängigkeiten (Feld `nutzt` der App-Dateien): gepuffert, nie beim Seitenaufruf.
 *
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "NutztPruefung".
 */
export interface NutztPruefung {
  /**
   * so oft wird jede äußere Abhängigkeit geprüft
   */
  abstand_s: number;
  /**
   * so lange darf ihre Antwort dauern
   */
  frist_s: number;
}
/**
 * Messung der Plattenbelegung je Teil (Feld `daten` der App-Dateien, Volumes der Docker-Teile): selten, im
 * Hintergrund, gepuffert, nie beim Seitenaufruf.
 *
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Plattenmessung".
 */
export interface Plattenmessung {
  /**
   * so oft wird die Belegung jedes Teils gemessen
   */
  abstand_s: number;
  /**
   * so lange darf eine Messung (ein Ordner, die Docker-Abfrage) dauern
   */
  frist_s: number;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "AppAnsicht".
 */
export interface AppAnsicht {
  kennung: string;
  name: string;
  zweck: string | null;
  beschreibung: string;
  oberflaeche: string | null;
  arten: Art[];
  zustand: AppZustand;
  soll: Soll | null;
  gb_jetzt: number | null;
  eingeblendet_gb: number | null;
  cpu_prozent: number | null;
  platte_gb: number | null;
  teile: TeilAnsicht[];
  folge: string[];
  nutzt: NutzungAnsicht[];
  datei: string;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "TeilAnsicht".
 */
export interface TeilAnsicht {
  kennung: string;
  name: string;
  zweck: string | null;
  art: Art;
  port: number | null;
  braucht: string[];
  zustand: Zustand;
  fremd: boolean;
  programm: string | null;
  gb_jetzt: number | null;
  eingeblendet_gb: number | null;
  spitze_gb: number | null;
  schaetzung_gb: number;
  cpu_prozent: number | null;
  aktiv: boolean;
  soll: Soll | null;
  meldung: string;
  ordner: string;
  protokolldatei: string;
  pids: number[];
  laeuft_seit: number | null;
  daten: string[];
  platte_gb: number | null;
  platte_geprueft: number | null;
  platte_meldung: string;
}
/**
 * Eine äußere Abhängigkeit mit der letzten gepufferten Prüfung.
 *
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "NutzungAnsicht".
 */
export interface NutzungAnsicht {
  name: string;
  zweck: string;
  ziel: string;
  erreichbar: boolean | null;
  geprueft: number | null;
  meldung: string;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "DockerAnsicht".
 */
export interface DockerAnsicht {
  zustand: Zustand;
  gb_jetzt: number | null;
  soll: Soll | null;
  meldung: string;
  apps: string[];
  protokolldatei: string;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Ladefehler".
 */
export interface Ladefehler {
  datei: string;
  meldung: string;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "HausStand".
 */
export interface HausStand {
  geraete: GeraetAnsicht[];
  bereiche: Bereich[];
  apps: HausAppAnsicht[];
  fehler: string;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "GeraetAnsicht".
 */
export interface GeraetAnsicht {
  kennung: string;
  name: string;
  eigen: boolean;
  erreichbar: boolean | null;
  geprueft: number | null;
  meldung: string;
  kerne: number | null;
  last: number | null;
  cpu: number | null;
  ram_gb: number | null;
  ram_belegt_gb: number | null;
  platte_gb: number | null;
  platte_belegt_gb: number | null;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Bereich".
 */
export interface Bereich {
  kennung: string;
  name: string;
  symbol: string;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "HausAppAnsicht".
 */
export interface HausAppAnsicht {
  kennung: string;
  name: string;
  bereich: string;
  teile: HausTeil[];
  braucht: string[];
  gebraucht_von: string[];
  schaltbar: boolean;
  webapp: string | null;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "HausTeil".
 */
export interface HausTeil {
  kennung: string;
  name: string;
  voll: string;
  geraet: string;
  art: TeilArt;
  an: boolean | null;
  gestoert: boolean;
  schaltbar: boolean;
  autostart: boolean;
  mb: number | null;
  cpu: number | null;
  seit: number | null;
}
/**
 * Fassung des laufenden Programms; die Oberfläche vergleicht sie mit ihrer eingebauten und lädt bei Abweichung neu.
 *
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Fassung".
 */
export interface Fassung {
  version: string;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Ergebnis".
 */
export interface Ergebnis {
  ziel: string;
  erfolg: boolean;
  meldung: string;
}
/**
 * This interface was referenced by `Stellwerk`'s JSON-Schema
 * via the `definition` "Protokollauszug".
 */
export interface Protokollauszug {
  datei: string;
  zeilen: string[];
}
