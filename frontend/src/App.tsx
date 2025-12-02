import React from "react";
import "./App.css";
import Dashboard from "./pages/Dashboard";

const App: React.FC = () => {
  return (
    <div className="min-h-screen bg-gray-50">
      <Dashboard />
    </div>
  );
};

export default App;
