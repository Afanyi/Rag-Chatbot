export type Role = 'user' | 'bot';

export interface Source {
  label: string;
  source: string;
  chunk_index: number | string;
  distance?: number;
}

export interface Message {
  id: string;
  role: Role;
  text: string;
  timestamp: number;
  sources?: Source[]; // Sources pour les messages du bot
}
