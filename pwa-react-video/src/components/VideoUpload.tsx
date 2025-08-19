import React, { useState, useRef, useEffect, DragEvent } from "react";
import "../App.css";

interface VideoUploadProps {
  disabled: boolean;
  onFileSelect: (url: string | null, file?: File) => void;
  onYoutubeUrlSelect: (url: string) => void;
  onCameraSelect: () => void;
}

const VideoUpload: React.FC<VideoUploadProps> = ({
  disabled,
  onFileSelect,
  onYoutubeUrlSelect,
  onCameraSelect,
}) => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [localVideoUrl, setLocalVideoUrl] = useState<string | null>(null);
  const [youtubeUrl, setYoutubeUrl] = useState<string>("");
  const [isYoutubeUrlValid, setIsYoutubeUrlValid] = useState(false);
  const [isDraggingOver, setIsDraggingOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const urlToRevoke = localVideoUrl;
    return () => {
      if (urlToRevoke) {
        console.log("Revoking object URL:", urlToRevoke);
        URL.revokeObjectURL(urlToRevoke);
      }
    };
  }, [localVideoUrl]);

  useEffect(() => {
    console.log(
      "selectedFile changed:",
      selectedFile ? selectedFile.name : "null"
    );
  }, [selectedFile]);

  const handleFileChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    console.log("handleFileChange triggered");
    const file = event.target.files ? event.target.files[0] : null;

    if (localVideoUrl) {
      URL.revokeObjectURL(localVideoUrl);
      setLocalVideoUrl(null);
      onFileSelect(null);
    }

    if (file && file.type.startsWith("video/")) {
      console.log("[handleFileChange] Updating state for:", file.name);
      setSelectedFile(file);
      console.log("[handleFileChange] selectedFile updated to:", file.name);
      const url = URL.createObjectURL(file);
      setLocalVideoUrl(url);
      onFileSelect(url, file); // Pasar también el archivo
    } else {
      console.log("[handleFileChange] Invalid file type or no file.");
      setSelectedFile(null);
      setLocalVideoUrl(null);
      onFileSelect(null);
      if (file) {
        console.warn("Invalid file type. Please upload a video.");
      }
    }

    if (event.target) {
      event.target.value = "";
    }
  };

  const handleDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    setIsDraggingOver(false);
    if (disabled) return;

    console.log("handleDrop triggered");
    const droppedFile =
      event.dataTransfer.files && event.dataTransfer.files.length > 0
        ? event.dataTransfer.files[0]
        : null;

    if (localVideoUrl) {
      URL.revokeObjectURL(localVideoUrl);
      setLocalVideoUrl(null);
      onFileSelect(null);
    }

    if (droppedFile && droppedFile.type.startsWith("video/")) {
      console.log(
        "[handleDrop] Updating state directly for:",
        droppedFile.name
      );
      setSelectedFile(droppedFile);
      console.log("[handleDrop] selectedFile updated to:", droppedFile.name);
      const url = URL.createObjectURL(droppedFile);
      setLocalVideoUrl(url);
      onFileSelect(url, droppedFile); // Pasar también el archivo
    } else {
      console.log("[handleDrop] Invalid file type or no file (direct update).");
      setSelectedFile(null);
      setLocalVideoUrl(null);
      onFileSelect(null);
      if (droppedFile) {
        console.warn("Invalid file type. Please upload a video.");
      }
    }
  };

  const handleButtonClick = () => {
    fileInputRef.current?.click();
  };

  const handleDragOver = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    if (!disabled) {
      setIsDraggingOver(true);
    }
  };

  const handleDragLeave = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDraggingOver(false);
  };

  const handleYoutubeSubmit = () => {
    if (isYoutubeUrlValid) {
      onYoutubeUrlSelect(youtubeUrl);
    }
  };

  function validateYoutubeUrl(url: string): boolean {
    return /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+$/.test(url);
  }

  console.log(
    `Rendering VideoUpload - selectedFile state is ${
      selectedFile ? selectedFile.name : "null"
    }`
  );

  return (
    <div
      className={`video-upload-area ${isDraggingOver ? "drag-over" : ""}`}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      <input
        type="file"
        accept="video/*"
        onChange={handleFileChange}
        ref={fileInputRef}
        style={{ display: "none" }}
        disabled={disabled}
      />

      <div className="drop-zone-content">
        <div>
          <div className="grid text-center">
            <p>📁 Arrastre un video o haga clic para seleccionar</p>
          </div>

          <div className="grid text-center">
            <span className="supported-formats">
              Formatos soportados: MP4, WebM, AVI
            </span>
          </div>

          <div className="d-flex justify-content-center m-4">
            <div className="p-1 mr-auto">
              <button className="btn btn-warning" onClick={onCameraSelect}>
                Camara local
              </button>
            </div>
            <div className="p-1 md-auto">
              <button
                className="btn btn-primary"
                onClick={handleButtonClick}
                disabled={disabled}
              >
                Selecciona un archivo
              </button>
            </div>
          </div>

          <div
            className="position-relative d-inline-block m-4"
            style={{ width: "100%" }}
          >
            <input
              type="text"
              className="form-control youtube-input"
              placeholder="Insertar URL de video de YouTube"
              value={youtubeUrl}
              onChange={(e) => {
                const value = e.target.value;
                setYoutubeUrl(value);
                setIsYoutubeUrlValid(validateYoutubeUrl(value));
              }}
              disabled={disabled}
              style={{
                paddingRight: "40px",
              }}
            />

            <button
              className={`btn ${
                isYoutubeUrlValid ? "btn-success" : "btn-secondary"
              } confirmation-btn`}
              disabled={!isYoutubeUrlValid}
              onClick={handleYoutubeSubmit}
              style={{
                position: "absolute",
                top: "50%",
                right: "10px",
                transform: "translateY(-50%)",
                padding: "5px 10px",
                cursor: isYoutubeUrlValid ? "pointer" : "not-allowed",
              }}
            >
              ✔
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default VideoUpload;