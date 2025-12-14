'use client';

import ReactMarkdown from 'react-markdown';
import type { Message } from '../../lib/types';
import { format } from '../../lib/time';

export default function MessageBubble({ 
  message, 
  onReaction 
}: { 
  message: Message;
  onReaction?: (reaction: 'yes' | 'no') => void;
}) {
  const mine = message.role === 'user';
  const hasSources = !mine && message.sources && message.sources.length > 0;
  const shouldAskFeedback = !mine && message.ask_feedback && onReaction;

  const handleReaction = (reaction: 'yes' | 'no') => {
    if (onReaction) {
      onReaction(reaction);
    }
  };

  return (
    <div className={`row ${mine ? 'right' : 'left'}`}>
      <div className={`bubble ${mine ? 'mine' : 'theirs'}`}>
       

{/* 2. Hier ist die Änderung: ReactMarkdown statt nur {message.text} */}
        <div className="text">
          <ReactMarkdown
            // WICHTIG: Das erlaubt data:image URLs (Base64), die standardmäßig blockiert werden
            urlTransform={(value) => value} 
            components={{
              // Wir stylen das Bild (img)
              img: ({ node, ...props }) => {
                // Defensive Programmierung: Wenn kein Bild da ist, nichts rendern (verhindert den Error)
                if (!props.src) return null;

                return (
                  <img 
                    {...props} 
                    style={{ 
                      maxWidth: '100%', 
                      height: 'auto', 
                      borderRadius: '8px', 
                      marginTop: '10px',
                      border: '1px solid #eee',
                      backgroundColor: 'white' // Hilft bei transparenten Hintergründen
                    }} 
                    alt={props.alt || 'Analytics Chart'}
                  />
                );
              },
              // Links fett machen und in neuem Tab öffnen
              a: ({ node, ...props }) => (
                <a 
                  {...props} 
                  target="_blank" 
                  rel="noopener noreferrer" 
                  style={{ textDecoration: 'underline', fontWeight: 'bold' }} 
                />
              )
            }}
          >
            {message.text}
          </ReactMarkdown>
        </div>
        {/* Ende der Änderung */}

        {hasSources && message.sources && (
          <div className="sources">
            <div className="sources-label">📄 Quellen:</div>
            <div className="sources-list">
              {message.sources.map((source, idx) => (
                <span key={idx} className="source-badge" title={`Abschnitt ${source.chunk_index}`}>
                  {source.source.replace('.md', '')}
                </span>
              ))}
            </div>
          </div>
        )}
        {shouldAskFeedback && (
          <div className="feedback-section">
            <div className="feedback-question">
              War diese Antwort hilfreich und beantwortet sie deine Frage?
            </div>
            <div className="reactions">
              <button
                className="reaction-btn reaction-positive"
                onClick={() => handleReaction('yes')}
                title="Antwort war hilfreich"
              >
                👍 Ja
              </button>
              <button
                className="reaction-btn reaction-negative"
                onClick={() => handleReaction('no')}
                title="Antwort war nicht hilfreich"
              >
                👎 Nein
              </button>
            </div>
          </div>
        )}
        <div className="meta">{format(message.timestamp)}</div>
      </div>
    </div>
  );
}
