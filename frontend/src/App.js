import React, { useState, useEffect } from 'react';
import './App.css';

const API_BASE_URL = process.env.REACT_APP_BACKEND_URL;

function App() {
  const [currentView, setCurrentView] = useState('generate');
  const [prompt, setPrompt] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);
  const [generatedImages, setGeneratedImages] = useState([]);
  const [galleryImages, setGalleryImages] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [currentSessionId, setCurrentSessionId] = useState(null);
  const [selectedImageForEdit, setSelectedImageForEdit] = useState(null);
  const [editPrompt, setEditPrompt] = useState('');
  const [isEditing, setIsEditing] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [successMessage, setSuccessMessage] = useState('');

  // Load gallery on component mount
  useEffect(() => {
    loadGallery();
    loadSessions();
  }, []);

  const clearMessages = () => {
    setErrorMessage('');
    setSuccessMessage('');
  };

  const showError = (message) => {
    setErrorMessage(message);
    setTimeout(() => setErrorMessage(''), 5000);
  };

  const showSuccess = (message) => {
    setSuccessMessage(message);
    setTimeout(() => setSuccessMessage(''), 3000);
  };

  const generateImage = async () => {
    if (!prompt.trim()) {
      showError('Please enter a prompt');
      return;
    }

    setIsGenerating(true);
    clearMessages();
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/generate-image`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          prompt: prompt.trim(),
          session_id: currentSessionId
        }),
      });

      const data = await response.json();

      if (data.success) {
        setGeneratedImages(data.images);
        setCurrentSessionId(data.session_id);
        showSuccess(`Generated ${data.images.length} image(s) successfully!`);
        // Refresh gallery and sessions
        loadGallery();
        loadSessions();
      } else {
        showError(data.message || 'Failed to generate image');
      }
    } catch (error) {
      showError('Error generating image: ' + error.message);
    } finally {
      setIsGenerating(false);
    }
  };

  const editImage = async () => {
    if (!editPrompt.trim() || !selectedImageForEdit) {
      showError('Please enter editing instructions');
      return;
    }

    setIsEditing(true);
    clearMessages();
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/edit-image`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          prompt: editPrompt.trim(),
          image_base64: selectedImageForEdit.image_base64,
          session_id: currentSessionId
        }),
      });

      const data = await response.json();

      if (data.success) {
        setGeneratedImages(data.images);
        setCurrentSessionId(data.session_id);
        showSuccess(`Edited image successfully!`);
        setSelectedImageForEdit(null);
        setEditPrompt('');
        // Refresh gallery and sessions
        loadGallery();
        loadSessions();
      } else {
        showError(data.message || 'Failed to edit image');
      }
    } catch (error) {
      showError('Error editing image: ' + error.message);
    } finally {
      setIsEditing(false);
    }
  };

  const loadGallery = async (sessionId = null) => {
    try {
      const url = sessionId 
        ? `${API_BASE_URL}/api/gallery?session_id=${sessionId}&limit=50`
        : `${API_BASE_URL}/api/gallery?limit=50`;
      
      const response = await fetch(url);
      const data = await response.json();

      if (data.success) {
        setGalleryImages(data.images);
      }
    } catch (error) {
      console.error('Error loading gallery:', error);
    }
  };

  const loadSessions = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/sessions`);
      const data = await response.json();

      if (data.success) {
        setSessions(data.sessions);
      }
    } catch (error) {
      console.error('Error loading sessions:', error);
    }
  };

  const deleteImage = async (imageId) => {
    if (!window.confirm('Are you sure you want to delete this image?')) {
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/api/image/${imageId}`, {
        method: 'DELETE',
      });

      const data = await response.json();

      if (data.success) {
        showSuccess('Image deleted successfully');
        loadGallery();
        loadSessions();
      } else {
        showError('Failed to delete image');
      }
    } catch (error) {
      showError('Error deleting image: ' + error.message);
    }
  };

  const downloadImage = (imageData, filename) => {
    try {
      const link = document.createElement('a');
      link.href = `data:image/png;base64,${imageData}`;
      link.download = filename || `generated-image-${Date.now()}.png`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      showSuccess('Image downloaded successfully!');
    } catch (error) {
      showError('Error downloading image');
    }
  };

  const startNewSession = () => {
    setCurrentSessionId(null);
    setGeneratedImages([]);
    setSelectedImageForEdit(null);
    setEditPrompt('');
    showSuccess('Started new session');
  };

  const selectImageForEdit = (image) => {
    setSelectedImageForEdit(image);
    setCurrentView('edit');
    setEditPrompt(`Edit this image: `);
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString() + ' ' + 
           new Date(dateString).toLocaleTimeString();
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-purple-900 via-blue-900 to-indigo-900">
      {/* Header */}
      <div className="bg-black/20 backdrop-blur-sm border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <h1 className="text-3xl font-bold text-white flex items-center gap-3">
              <span className="text-4xl">🍌</span>
              Nano Banana Image Generator
            </h1>
            <div className="flex items-center gap-2">
              {currentSessionId && (
                <span className="text-sm text-purple-200 bg-purple-500/20 px-3 py-1 rounded-full">
                  Session: {currentSessionId.slice(0, 8)}...
                </span>
              )}
              <button
                onClick={startNewSession}
                className="bg-yellow-500 hover:bg-yellow-600 text-black px-4 py-2 rounded-lg font-medium transition-colors"
              >
                New Session
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Messages */}
      {errorMessage && (
        <div className="max-w-7xl mx-auto px-4 pt-4">
          <div className="bg-red-500/20 border border-red-500/50 text-red-200 px-4 py-3 rounded-lg">
            {errorMessage}
          </div>
        </div>
      )}
      
      {successMessage && (
        <div className="max-w-7xl mx-auto px-4 pt-4">
          <div className="bg-green-500/20 border border-green-500/50 text-green-200 px-4 py-3 rounded-lg">
            {successMessage}
          </div>
        </div>
      )}

      <div className="max-w-7xl mx-auto px-4 py-8">
        {/* Navigation */}
        <div className="flex gap-2 mb-8">
          <button
            onClick={() => setCurrentView('generate')}
            className={`px-6 py-3 rounded-lg font-medium transition-all ${
              currentView === 'generate'
                ? 'bg-purple-600 text-white shadow-lg'
                : 'bg-white/10 text-purple-200 hover:bg-white/20'
            }`}
          >
            Generate Images
          </button>
          <button
            onClick={() => setCurrentView('edit')}
            className={`px-6 py-3 rounded-lg font-medium transition-all ${
              currentView === 'edit'
                ? 'bg-purple-600 text-white shadow-lg'
                : 'bg-white/10 text-purple-200 hover:bg-white/20'
            }`}
          >
            Edit Images
          </button>
          <button
            onClick={() => setCurrentView('gallery')}
            className={`px-6 py-3 rounded-lg font-medium transition-all ${
              currentView === 'gallery'
                ? 'bg-purple-600 text-white shadow-lg'
                : 'bg-white/10 text-purple-200 hover:bg-white/20'
            }`}
          >
            Gallery
          </button>
          <button
            onClick={() => setCurrentView('sessions')}
            className={`px-6 py-3 rounded-lg font-medium transition-all ${
              currentView === 'sessions'
                ? 'bg-purple-600 text-white shadow-lg'
                : 'bg-white/10 text-purple-200 hover:bg-white/20'
            }`}
          >
            Sessions
          </button>
        </div>

        {/* Generate View */}
        {currentView === 'generate' && (
          <div className="space-y-8">
            <div className="bg-white/10 backdrop-blur-sm rounded-2xl p-8 border border-white/20">
              <h2 className="text-2xl font-bold text-white mb-6">Generate New Images</h2>
              
              <div className="space-y-6">
                <div>
                  <label className="block text-purple-200 text-sm font-medium mb-2">
                    Image Prompt
                  </label>
                  <textarea
                    value={prompt}
                    onChange={(e) => setPrompt(e.target.value)}
                    placeholder="Describe the image you want to generate... (e.g., 'A cute cat eating a nano-banana in a fancy restaurant under the gemini constellation')"
                    className="w-full px-4 py-3 bg-black/30 border border-white/20 rounded-lg text-white placeholder-gray-400 focus:border-purple-400 focus:outline-none focus:ring-2 focus:ring-purple-400/50 resize-none"
                    rows="4"
                  />
                </div>
                
                <button
                  onClick={generateImage}
                  disabled={isGenerating || !prompt.trim()}
                  className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700 disabled:from-gray-600 disabled:to-gray-700 text-white font-medium py-4 px-6 rounded-lg transition-all disabled:cursor-not-allowed flex items-center justify-center gap-3"
                >
                  {isGenerating ? (
                    <>
                      <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                      Generating Image...
                    </>
                  ) : (
                    <>
                      <span className="text-xl">✨</span>
                      Generate Image
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Generated Images Display */}
            {generatedImages.length > 0 && (
              <div className="bg-white/10 backdrop-blur-sm rounded-2xl p-8 border border-white/20">
                <h3 className="text-xl font-bold text-white mb-6">Generated Images</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {generatedImages.map((image, index) => (
                    <div key={index} className="bg-black/30 rounded-lg overflow-hidden border border-white/10">
                      <img
                        src={`data:${image.mime_type};base64,${image.image_base64}`}
                        alt="Generated"
                        className="w-full h-64 object-cover"
                      />
                      <div className="p-4 space-y-3">
                        <div className="flex gap-2">
                          <button
                            onClick={() => downloadImage(image.image_base64, `generated-${Date.now()}.png`)}
                            className="flex-1 bg-green-600 hover:bg-green-700 text-white px-3 py-2 rounded text-sm font-medium transition-colors"
                          >
                            Download
                          </button>
                          <button
                            onClick={() => selectImageForEdit(image)}
                            className="flex-1 bg-blue-600 hover:bg-blue-700 text-white px-3 py-2 rounded text-sm font-medium transition-colors"
                          >
                            Edit
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Edit View */}
        {currentView === 'edit' && (
          <div className="space-y-8">
            <div className="bg-white/10 backdrop-blur-sm rounded-2xl p-8 border border-white/20">
              <h2 className="text-2xl font-bold text-white mb-6">Edit Images</h2>
              
              {!selectedImageForEdit ? (
                <div className="text-center py-12">
                  <div className="text-6xl mb-4">🎨</div>
                  <p className="text-purple-200 text-lg mb-6">
                    Select an image from the gallery to start editing
                  </p>
                  <button
                    onClick={() => setCurrentView('gallery')}
                    className="bg-purple-600 hover:bg-purple-700 text-white px-6 py-3 rounded-lg font-medium transition-colors"
                  >
                    Browse Gallery
                  </button>
                </div>
              ) : (
                <div className="space-y-6">
                  <div className="flex gap-6">
                    <div className="flex-shrink-0">
                      <div className="w-64 h-64 bg-black/30 rounded-lg overflow-hidden border border-white/10">
                        <img
                          src={`data:${selectedImageForEdit.mime_type};base64,${selectedImageForEdit.image_base64}`}
                          alt="Selected for editing"
                          className="w-full h-full object-cover"
                        />
                      </div>
                    </div>
                    <div className="flex-1 space-y-4">
                      <div>
                        <label className="block text-purple-200 text-sm font-medium mb-2">
                          Editing Instructions
                        </label>
                        <textarea
                          value={editPrompt}
                          onChange={(e) => setEditPrompt(e.target.value)}
                          placeholder="Describe how you want to modify this image... (e.g., 'Add a sunset background', 'Change the color to blue', 'Add flowers around the subject')"
                          className="w-full px-4 py-3 bg-black/30 border border-white/20 rounded-lg text-white placeholder-gray-400 focus:border-purple-400 focus:outline-none focus:ring-2 focus:ring-purple-400/50 resize-none"
                          rows="6"
                        />
                      </div>
                      
                      <div className="flex gap-3">
                        <button
                          onClick={editImage}
                          disabled={isEditing || !editPrompt.trim()}
                          className="flex-1 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 disabled:from-gray-600 disabled:to-gray-700 text-white font-medium py-3 px-6 rounded-lg transition-all disabled:cursor-not-allowed flex items-center justify-center gap-3"
                        >
                          {isEditing ? (
                            <>
                              <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white"></div>
                              Editing Image...
                            </>
                          ) : (
                            <>
                              <span className="text-xl">🎨</span>
                              Edit Image
                            </>
                          )}
                        </button>
                        <button
                          onClick={() => {
                            setSelectedImageForEdit(null);
                            setEditPrompt('');
                          }}
                          className="bg-gray-600 hover:bg-gray-700 text-white px-6 py-3 rounded-lg font-medium transition-colors"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Edited Images Display */}
            {generatedImages.length > 0 && (
              <div className="bg-white/10 backdrop-blur-sm rounded-2xl p-8 border border-white/20">
                <h3 className="text-xl font-bold text-white mb-6">Edited Images</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {generatedImages.map((image, index) => (
                    <div key={index} className="bg-black/30 rounded-lg overflow-hidden border border-white/10">
                      <img
                        src={`data:${image.mime_type};base64,${image.image_base64}`}
                        alt="Edited"
                        className="w-full h-64 object-cover"
                      />
                      <div className="p-4">
                        <button
                          onClick={() => downloadImage(image.image_base64, `edited-${Date.now()}.png`)}
                          className="w-full bg-green-600 hover:bg-green-700 text-white px-3 py-2 rounded text-sm font-medium transition-colors"
                        >
                          Download
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* Gallery View */}
        {currentView === 'gallery' && (
          <div className="space-y-8">
            <div className="bg-white/10 backdrop-blur-sm rounded-2xl p-8 border border-white/20">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-white">Image Gallery</h2>
                <button
                  onClick={() => loadGallery()}
                  className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-lg font-medium transition-colors"
                >
                  Refresh
                </button>
              </div>
              
              {galleryImages.length === 0 ? (
                <div className="text-center py-12">
                  <div className="text-6xl mb-4">🖼️</div>
                  <p className="text-purple-200 text-lg">
                    No images in gallery yet. Generate some images to see them here!
                  </p>
                </div>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
                  {galleryImages.map((image) => (
                    <div key={image.id} className="bg-black/30 rounded-lg overflow-hidden border border-white/10 group">
                      <img
                        src={`data:${image.mime_type};base64,${image.image_base64}`}
                        alt="Gallery"
                        className="w-full h-48 object-cover"
                      />
                      <div className="p-4 space-y-3">
                        <p className="text-white text-sm line-clamp-2">
                          {image.prompt}
                        </p>
                        <div className="flex items-center gap-2 text-xs text-purple-300">
                          <span className={`px-2 py-1 rounded-full text-xs ${
                            image.operation_type === 'generate' 
                              ? 'bg-green-500/20 text-green-300' 
                              : 'bg-blue-500/20 text-blue-300'
                          }`}>
                            {image.operation_type}
                          </span>
                          <span>{formatDate(image.created_at)}</span>
                        </div>
                        <div className="flex gap-2">
                          <button
                            onClick={() => selectImageForEdit(image)}
                            className="flex-1 bg-blue-600 hover:bg-blue-700 text-white px-3 py-2 rounded text-sm font-medium transition-colors"
                          >
                            Edit
                          </button>
                          <button
                            onClick={() => downloadImage(image.image_base64, `image-${image.id}.png`)}
                            className="flex-1 bg-green-600 hover:bg-green-700 text-white px-3 py-2 rounded text-sm font-medium transition-colors"
                          >
                            Download
                          </button>
                          <button
                            onClick={() => deleteImage(image.id)}
                            className="bg-red-600 hover:bg-red-700 text-white px-3 py-2 rounded text-sm font-medium transition-colors"
                          >
                            🗑️
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

        {/* Sessions View */}
        {currentView === 'sessions' && (
          <div className="space-y-8">
            <div className="bg-white/10 backdrop-blur-sm rounded-2xl p-8 border border-white/20">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-2xl font-bold text-white">Sessions</h2>
                <button
                  onClick={loadSessions}
                  className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-lg font-medium transition-colors"
                >
                  Refresh
                </button>
              </div>
              
              {sessions.length === 0 ? (
                <div className="text-center py-12">
                  <div className="text-6xl mb-4">📁</div>
                  <p className="text-purple-200 text-lg">
                    No sessions found. Start generating images to create sessions!
                  </p>
                </div>
              ) : (
                <div className="space-y-4">
                  {sessions.map((session) => (
                    <div key={session.session_id} className="bg-black/30 rounded-lg p-6 border border-white/10 hover:border-white/20 transition-colors">
                      <div className="flex items-center justify-between">
                        <div className="flex-1">
                          <div className="flex items-center gap-3 mb-2">
                            <h3 className="text-white font-medium">
                              Session: {session.session_id.slice(0, 12)}...
                            </h3>
                            <span className="bg-purple-500/20 text-purple-300 px-2 py-1 rounded-full text-xs">
                              {session.image_count} images
                            </span>
                          </div>
                          <p className="text-purple-200 text-sm mb-2 line-clamp-1">
                            Latest: {session.latest_prompt}
                          </p>
                          <div className="text-xs text-purple-300">
                            Created: {formatDate(session.first_created)} • 
                            Last active: {formatDate(session.last_created)}
                          </div>
                        </div>
                        <div className="flex gap-2">
                          <button
                            onClick={() => {
                              setCurrentSessionId(session.session_id);
                              loadGallery(session.session_id);
                              setCurrentView('gallery');
                            }}
                            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                          >
                            View Images
                          </button>
                          <button
                            onClick={() => {
                              setCurrentSessionId(session.session_id);
                              setCurrentView('generate');
                            }}
                            className="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
                          >
                            Continue
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;