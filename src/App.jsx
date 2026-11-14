import React from 'react';
import Sidebar from './components/Sidebar';
import './App.css';

export function App() {
  return (
    <div className="stechgrow-os-layout">
      {/* Left Sidebar */}
      <Sidebar />

      {/* Main Content Area - Left empty per requirement: "Do not build the main content area yet" */}
      <main className="stechgrow-main-viewport" aria-label="Main Content Area" />
    </div>
  );
}

export default App;
