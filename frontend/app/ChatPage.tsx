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
  // --- NEUE FUNKTION FÜR DEN BUTTON ---
  const openDashboard = () => {
    // Öffnet den FastAPI Endpunkt
    window.open('http://localhost:8000/dashboard', '_blank');
  };


  return (
    <main className="container">
      <section className="card">
        <div className="header">
          <div className="header-content">
            <h1>HR-Chat</h1>
            <p className="header-subtitle">Fragen zu Unternehmensrichtlinien</p>
          </div>
          <div className="header-actions">
            {/* --- NEUER BUTTON START --- */}
            <button
              onClick={openDashboard}
              style={{
                marginRight: '10px',
                padding: '6px 12px',
                borderRadius: '6px',
                border: '1px solid #ddd',
                cursor: 'pointer',
                background: isDark ? '#333' : '#fff', // Passt sich Darkmode an
                color: isDark ? '#fff' : '#333',
                fontSize: '0.9rem'
              }}
              title="Öffne Business Analytics Dashboard"
            >
              Analytics
            </button>
            {/* --- NEUER BUTTON ENDE --- */}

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
