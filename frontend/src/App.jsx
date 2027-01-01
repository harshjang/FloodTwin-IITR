import Scene3D from "./components/Scene3D";

function App() {
  return (
    <main className="application">

      <Scene3D />

      <header className="project-header">
        <span className="eyebrow">
          IIT ROORKEE
        </span>

        <h1>FloodTwin</h1>

        <p>Campus Flood Digital Twin</p>
      </header>

      <aside className="controls-panel">
        <h3>Navigation</h3>

        <p>Left drag — Rotate</p>
        <p>Right drag — Pan</p>
        <p>Scroll — Zoom</p>
      </aside>

      <div className="scene-status">
        Synthetic test environment · 10 m grid
      </div>

    </main>
  );
}

export default App;