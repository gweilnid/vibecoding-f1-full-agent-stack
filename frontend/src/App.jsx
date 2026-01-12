import { useState } from 'react'
import ReactMarkdown from 'react-markdown'

// Available Grand Prix locations
const GPS = [
    "Bahrain", "Saudi Arabia", "Australia", "Azerbaijan", "Miami",
    "Monaco", "Spain", "Canada", "Austria", "Great Britain",
    "Hungary", "Belgium", "Netherlands", "Italy", "Singapore",
    "Japan", "Qatar", "United States", "Mexico", "Brazil", "Las Vegas", "Abu Dhabi"
]

const YEARS = [2023, 2024, 2025, 2026]

function App() {
    const [year, setYear] = useState(2023)
    const [gp, setGp] = useState("Italy")
    const [loading, setLoading] = useState(false)
    const [status, setStatus] = useState("")
    const [report, setReport] = useState("")
    const [error, setError] = useState("")

    const analyzeRace = async () => {
        setLoading(true)
        setStatus("Initializing analysis...")
        setReport("")
        setError("")

        try {
            // Use SSE streaming endpoint
            const response = await fetch('/api/analyze/stream', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ year, gp })
            })

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`)
            }

            const reader = response.body.getReader()
            const decoder = new TextDecoder()
            let buffer = ""

            while (true) {
                const { done, value } = await reader.read()
                if (done) break

                buffer += decoder.decode(value, { stream: true })
                const lines = buffer.split('\n')
                buffer = lines.pop() || ""

                for (const line of lines) {
                    if (line.startsWith('data:')) {
                        try {
                            const data = JSON.parse(line.slice(5).trim())
                            if (data.stage) {
                                setStatus(data.message)
                            }
                            if (data.report) {
                                setReport(data.report)
                                setStatus("")
                            }
                            if (data.error) {
                                setError(data.error)
                            }
                        } catch (e) {
                            // Ignore parse errors for incomplete chunks
                        }
                    }
                }
            }
        } catch (err) {
            setError(err.message)
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="app">
            <header className="header">
                <h1><span>F1</span> Race Analyst</h1>
                <p className="subtitle">AI-Powered Multi-Agent Strategy Analysis</p>
            </header>

            <main className="main-content">
                {/* Analysis Form */}
                <div className="form-card">
                    <h2>Select Race</h2>
                    <div className="form-grid">
                        <div className="form-group">
                            <label htmlFor="year">Season</label>
                            <select
                                id="year"
                                value={year}
                                onChange={(e) => setYear(Number(e.target.value))}
                                disabled={loading}
                            >
                                {YEARS.map(y => (
                                    <option key={y} value={y}>{y}</option>
                                ))}
                            </select>
                        </div>
                        <div className="form-group">
                            <label htmlFor="gp">Grand Prix</label>
                            <select
                                id="gp"
                                value={gp}
                                onChange={(e) => setGp(e.target.value)}
                                disabled={loading}
                            >
                                {GPS.map(g => (
                                    <option key={g} value={g}>{g}</option>
                                ))}
                            </select>
                        </div>
                    </div>
                    <button
                        className={`analyze-btn ${loading ? 'loading' : ''}`}
                        onClick={analyzeRace}
                        disabled={loading}
                    >
                        {loading ? 'Analyzing...' : '🏁 Analyze Race Strategy'}
                    </button>
                </div>

                {/* Status */}
                {status && (
                    <div className="status-card">
                        <div className="status-indicator"></div>
                        <span className="message">{status}</span>
                    </div>
                )}

                {/* Loading Animation */}
                {loading && !report && (
                    <div className="loading-animation">
                        <div className="bar"></div>
                        <div className="bar"></div>
                        <div className="bar"></div>
                        <div className="bar"></div>
                        <div className="bar"></div>
                    </div>
                )}

                {/* Error */}
                {error && (
                    <div className="error-card">
                        <h3>⚠️ Analysis Error</h3>
                        <p>{error}</p>
                    </div>
                )}

                {/* Report */}
                {report && (
                    <div className="report-card">
                        <h2>Race Analysis Report</h2>
                        <div className="report-content">
                            <ReactMarkdown>{report}</ReactMarkdown>
                        </div>
                    </div>
                )}
            </main>
        </div>
    )
}

export default App
