'use client';

import { useCallback } from 'react';
import ChatWindow from './components/ChatWindow';
import Composer from './components/Composer';
import { useChatState } from './hooks/useChatState';
import { useDarkMode } from './hooks/useDarkMode';

export default function ChatPage() {
  const { messages, send, pending, connected } = useChatState();
  const { isDark, toggleDarkMode } = useDarkMode();

  const handleSend = useCallback(
    (text: string) => {
      if (typeof send === 'function') {
        send(text);
      } else {
        // Failsafe: avoid crashing the UI
        // You can also show a toast here if you want
        console.error('send is not a function at runtime:', send);
      }
    },
    [send],
  );

  return (
    <main className="container">
      <section className="card">
        <div className="header">
          <div className="header-content">
            <h1>HR-Chat</h1>
            <p className="header-subtitle">Fragen zu Unternehmensrichtlinien</p>
          </div>
          <div className="header-actions">
            {!connected && (
              <div className="connection-status offline">
                <span className="status-dot"></span>
                Verbindung zum Server...
              </div>
            )}
            <button
              className="dark-mode-toggle"
              onClick={toggleDarkMode}
              aria-label="Dark Mode umschalten"
              title={isDark ? 'Hellmodus aktivieren' : 'Dunkelmodus aktivieren'}
            >
              {isDark ? '☀️' : '🌙'}
            </button>
          </div>
        </div>
        <ChatWindow 
          messages={messages} 
          pending={pending} 
          onReaction={(reaction) => handleSend(reaction === 'yes' ? 'yes' : 'no')}
        />
        <Composer onSend={handleSend} disabled={pending} />
      </section>
    </main>
  );
}
