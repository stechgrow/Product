import React, { useState, useEffect, useMemo, useRef } from 'react';
import { ClipboardFileIcon, ShareIcon } from '../DatasetOverview/DatasetIcons';
import './ShareModal.css';

async function copyTextToClipboard(text, inputEl = null) {
  if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // Fall through to execCommand fallback
    }
  }

  if (typeof document !== 'undefined') {
    if (inputEl && typeof inputEl.select === 'function') {
      try {
        inputEl.focus();
        inputEl.select();
        inputEl.setSelectionRange(0, inputEl.value.length);
        if (document.execCommand('copy')) {
          return true;
        }
      } catch {
        // Fall through to temporary textarea
      }
    }

    const textarea = document.createElement('textarea');
    textarea.value = text;
    textarea.style.position = 'fixed';
    textarea.style.top = '0';
    textarea.style.left = '0';
    textarea.style.width = '1px';
    textarea.style.height = '1px';
    textarea.style.padding = '0';
    textarea.style.border = 'none';
    textarea.style.outline = 'none';
    textarea.style.boxShadow = 'none';
    textarea.style.background = 'transparent';
    document.body.appendChild(textarea);
    textarea.focus();
    textarea.select();
    textarea.setSelectionRange(0, text.length);
    let copied = false;
    try {
      copied = document.execCommand('copy');
    } catch {
      copied = false;
    }
    document.body.removeChild(textarea);
    return copied;
  }

  return false;
}

export function ShareModal({ isOpen, onClose, dataset }) {
  const [statusMessage, setStatusMessage] = useState('');
  const [statusType, setStatusType] = useState('success');
  const [isCopied, setIsCopied] = useState(false);
  const linkInputRef = useRef(null);

  const shareUrl = useMemo(() => {
    if (typeof window === 'undefined') return '';
    try {
      const url = new URL(window.location.href);
      if (dataset?.id) {
        url.searchParams.set('dataset', dataset.id);
      }
      return url.toString();
    } catch {
      return window.location.href;
    }
  }, [dataset?.id, isOpen]);

  useEffect(() => {
    if (!isOpen) {
      setStatusMessage('');
      setStatusType('success');
      setIsCopied(false);
      return;
    }

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen || !dataset) return null;

  const triggerCopiedFeedback = (message = 'Link copied to clipboard!') => {
    setStatusType('success');
    setStatusMessage(message);
    setIsCopied(true);
  };

  const handleCopyLink = async () => {
    const ok = await copyTextToClipboard(shareUrl, linkInputRef.current);
    if (ok) {
      triggerCopiedFeedback('Link copied to clipboard!');
    } else {
      setStatusType('error');
      setStatusMessage('Unable to copy automatically. Please copy the link manually.');
    }
  };

  const handleWebShare = async () => {
    if (typeof navigator !== 'undefined' && typeof navigator.share === 'function') {
      try {
        await navigator.share({
          title: dataset.filename,
          text: `${dataset.filename} (${dataset.subtitle})`,
          url: shareUrl,
        });
        setStatusType('success');
        setStatusMessage('Shared successfully!');
        return;
      } catch (err) {
        if (err?.name === 'AbortError') {
          return;
        }
        // Non-abort error: fall back to clipboard copy
      }
    }

    const ok = await copyTextToClipboard(shareUrl, linkInputRef.current);
    if (ok) {
      triggerCopiedFeedback('Web Share unavailable — link copied to clipboard!');
    } else {
      setStatusType('error');
      setStatusMessage('Unable to share or copy link automatically.');
    }
  };

  return (
    <div
      className="share-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="share-modal-title"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="share-modal-card">
        <div className="share-modal-header">
          <div>
            <h2 id="share-modal-title" className="share-modal-title">
              Share Dataset
            </h2>
            <p className="share-modal-subtitle">
              Share a direct link to this dataset overview
            </p>
          </div>
          <button
            type="button"
            className="share-modal-close"
            onClick={onClose}
            aria-label="Close Share Dialog"
          >
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none">
              <path
                d="M18 6L6 18M6 6L18 18"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </button>
        </div>

        <div className="share-dataset-summary">
          <div className="share-dataset-icon" aria-hidden="true">
            <ClipboardFileIcon size={18} />
          </div>
          <div className="share-dataset-meta">
            <div className="share-dataset-name" title={dataset.filename}>
              {dataset.filename}
            </div>
            <div className="share-dataset-sub" title={dataset.subtitle}>
              {dataset.subtitle}
            </div>
          </div>
          <span className="share-dataset-badge">{dataset.status}</span>
        </div>

        <label className="share-link-label" htmlFor="share-link-input">
          Dataset Link
        </label>
        <div className="share-link-row">
          <input
            ref={linkInputRef}
            id="share-link-input"
            type="text"
            className="share-link-input"
            value={shareUrl}
            readOnly
            onFocus={(e) => e.target.select()}
            aria-label="Shareable dataset link"
          />
          <button
            type="button"
            className="share-copy-btn"
            onClick={handleCopyLink}
          >
            {isCopied ? 'Copied!' : 'Copy Link'}
          </button>
        </div>

        {statusMessage && (
          <div
            className={`share-feedback ${statusType === 'error' ? 'error' : 'success'}`}
            role="status"
            aria-live="polite"
          >
            {statusMessage}
          </div>
        )}

        <div className="share-modal-footer">
          <button
            type="button"
            className="share-native-btn"
            onClick={handleWebShare}
          >
            <ShareIcon size={18} />
            <span>Share via System</span>
          </button>
          <button
            type="button"
            className="share-done-btn"
            onClick={onClose}
          >
            Done
          </button>
        </div>
      </div>
    </div>
  );
}

export default ShareModal;
