/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Reserved user id for ephemeral (logged-out) likes; must stay below 1. */
  readonly VITE_EPHEMERAL_USER_ID?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
