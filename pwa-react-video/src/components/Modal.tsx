import React, { useState } from 'react';

interface ModalProps {
  show: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  onSave?: () => void;
  saveButtonText?: string;
  saveButtonDisabled?: boolean;
}

const Modal: React.FC<ModalProps> = ({ 
  show, 
  onClose, 
  title, 
  children, 
  onSave, 
  saveButtonText = "Guardar", 
  saveButtonDisabled = false 
}) => {
  if (!show) return null;

  return (
    <div className="modal-container" style={{
      position: 'fixed',
      top: 0,
      left: 0,
      right: 0,
      bottom: 0,
      zIndex: 1050,
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center'
    }}>
      <div className="modal-backdrop" style={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        backgroundColor: 'rgba(0, 0, 0, 0.5)',
        zIndex: 1051
      }} onClick={onClose}></div>
      
      <div className="modal-dialog modal-dialog-centered" role="document" style={{
        position: 'relative',
        zIndex: 1055,
        maxWidth: '500px',
        width: '100%',
        margin: '1.75rem auto'
      }}>
        <div className="modal-content" style={{
          position: 'relative',
          display: 'flex',
          flexDirection: 'column',
          width: '100%',
          backgroundColor: '#fff',
          backgroundClip: 'padding-box',
          border: '1px solid rgba(0, 0, 0, 0.2)',
          borderRadius: '0.3rem',
          boxShadow: '0 0.5rem 1rem rgba(0, 0, 0, 0.5)',
          outline: 0,
          color: '#212529'
        }}>
          <div className="modal-header bg-success text-white" style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            padding: '1rem',
            borderBottom: '1px solid #e9ecef',
            borderTopLeftRadius: '0.3rem',
            borderTopRightRadius: '0.3rem'
          }}>
            <h5 className="modal-title">{title}</h5>
            <button 
              type="button" 
              className="btn-close btn-close-white" 
              onClick={onClose} 
              aria-label="Close"
              style={{
                padding: '0.5rem',
                backgroundColor: 'transparent',
                border: 0
              }}
            ></button>
          </div>
          <div className="modal-body" style={{
            position: 'relative',
            flex: '1 1 auto',
            padding: '1rem'
          }}>
            {children}
          </div>
          <div className="modal-footer" style={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'flex-end',
            padding: '0.75rem',
            borderTop: '1px solid #e9ecef'
          }}>
            <button 
              type="button" 
              className="btn btn-secondary" 
              onClick={onClose}
              style={{
                marginRight: '0.5rem'
              }}
            >
              Cancelar
            </button>
            {onSave && (
              <button 
                type="button" 
                className="btn btn-success" 
                onClick={onSave}
                disabled={saveButtonDisabled}
              >
                {saveButtonText}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default Modal;