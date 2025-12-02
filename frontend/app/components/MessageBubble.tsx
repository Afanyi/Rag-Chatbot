'use client';

import type { Message } from '../../lib/types';
import { format } from '../../lib/time';

export default function MessageBubble({ message }: { message: Message }) {
  const mine = message.role === 'user';
  const hasSources = !mine && message.sources && message.sources.length > 0;

  return (
    <div className={`row ${mine ? 'right' : 'left'}`}>
      <div className={`bubble ${mine ? 'mine' : 'theirs'}`}>
        <div className="text">{message.text}</div>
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
        <div className="meta">{format(message.timestamp)}</div>
      </div>
    </div>
  );
}
