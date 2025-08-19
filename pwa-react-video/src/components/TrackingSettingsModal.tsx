import React, { useState } from "react";
import Modal from "./Modal";
import "./TrackingSettingsModal.css";

interface TrackingSettingsModalProps {
  show: boolean;
  onClose: () => void;
  onSubmit: (settings: TrackingSettings) => void;
  isConnected: boolean;
  camera: boolean;
}

export interface TrackingSettings {
  mode: "OFFLINE" | "ONLINE";
  fps: number;
  resolution: "low" | "medium" | "high";
  processQuality: "min" | "mid-low" | "mid-high" | "max";
  processGroup: boolean;
}

const TrackingSettingsModal: React.FC<TrackingSettingsModalProps> = ({
  show,
  onClose,
  onSubmit,
  isConnected,
  camera,
}) => {
  const [settings, setSettings] = useState<TrackingSettings>({
    mode: "OFFLINE", // default to OFFLINE mode
    fps: 15, // default to 15 FPS
    resolution: "medium", // default to medium resolution
    processQuality: "mid-low", // default to MEDIUM LOW processQuality
    processGroup: false,
  });
  const handleChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const { name, value } = e.target;

    // For FPS, convert the string value to a number
    if (name === "fps") {
      setSettings((prev) => ({
        ...prev,
        [name]: parseInt(value, 10),
      }));
    } else {
      setSettings((prev) => ({
        ...prev,
        [name]: value,
      }));
    }
  };

  const handleSubmit = () => {
    onSubmit(settings);
    onClose();
  };

  return (
    <Modal
      show={show}
      onClose={onClose}
      title="Configuración de Tracking de Video"
      onSave={handleSubmit}
      saveButtonText="Procesar"
      saveButtonDisabled={!isConnected}
    >
      <form className="tracking-settings-form">
        <div className="mb-3">
          <label htmlFor="mode" className="form-label">
            Modo de Procesamiento:
          </label>
          <select
            id="mode"
            name="mode"
            className="form-select"
            value={settings.mode}
            onChange={handleChange}
          >
            <option value="OFFLINE">OFFLINE</option>
            <option value="ONLINE">ONLINE</option>
          </select>
        </div>
        {/* Solo mostrar FPS y resolución si NO es cámara */}
        {camera && (
          <>
            <div className="mb-3">
              <label htmlFor="fps" className="form-label">
                Cantidad de FPS:
              </label>
              <select
                id="fps"
                name="fps"
                className="form-select"
                value={settings.fps}
                onChange={handleChange}
              >
                <option value="10">10 FPS</option>
                <option value="15">15 FPS</option>
                <option value="30">30 FPS</option>
                <option value="60">60 FPS</option>
              </select>
            </div>

            <div className="mb-3">
              <label htmlFor="resolution" className="form-label">
                Resolución esperada del Tracking:
              </label>
              <select
                id="resolution"
                name="resolution"
                className="form-select"
                value={settings.resolution}
                onChange={handleChange}
              >
                <option value="low">BAJA (640x480)</option>
                <option value="medium">MEDIA (1280x720)</option>
                <option value="high">ALTA (1920x1080)</option>
              </select>
            </div>
          </>
        )}
        <div className="mb-3">
          <label htmlFor="processQuality" className="form-label">
            Calidad de Procesamiento:
          </label>
          <select
            id="processQuality"
            name="processQuality"
            className="form-select"
            value={settings.processQuality}
            onChange={handleChange}
          >
            <option value="min">BAJA</option>
            <option value="mid-low">MEDIA-BAJA</option>
            <option value="mid-high">MEDIA-ALTA</option>
            <option value="max">ALTA</option>
          </select>
          <small className="form-text text-muted">
            De este valor depende la certeza de la detección de objetos.
          </small>
          <div className="d-flex align-items-center mb-1">
            <div className="form-check">
              <input
                type="checkbox"
                className="form-check-input"
                id="processGroupCheckbox"
                checked={settings.processGroup}
                onChange={(e) =>
                  setSettings({
                    ...settings,
                    processGroup: e.target.checked,
                  })
                }
              />
              <label
                className="form-check-label"
                htmlFor="processGroupCheckbox"
              >
                Procesar Grupos
              </label>
            </div>
          </div>
        </div>

        {!isConnected && (
          <div className="alert alert-warning" role="alert">
            <span className="status-indicator status-disconnected"></span>
            Desconectado del servidor. No se puede iniciar el procesamiento.
          </div>
        )}

        {isConnected && (
          <div className="alert alert-success" role="alert">
            <span className="status-indicator status-connected"></span>
            Conectado al servidor. Listo para procesar.
          </div>
        )}
      </form>
    </Modal>
  );
};

export default TrackingSettingsModal;
