import React from 'react';

export function ImportPanel({ onImport, onImportSample, sampleUrl, importMessage, importError, loading }) {
  return (
    <section className="campaign-import" aria-labelledby="import-title">
      <h2 id="import-title">Import campaigns</h2>
      <div className="campaign-import-actions">
        <button type="button" onClick={onImportSample} disabled={loading}>Import sample CSV</button>
        <a href={sampleUrl} download>Download sample CSV</a>
        <label>
          Upload CSV or JSON
          <input type="file" accept=".csv,.json,application/json,text/csv" onChange={onImport} disabled={loading} />
        </label>
      </div>
      {importMessage && <p role="status">{importMessage}</p>}
      {importError && (
        <div role="alert" className="campaign-import-error">
          <p>{importError.message}</p>
          {importError.rows.length > 0 && (
            <ul>
              {importError.rows.map(({ row, field, message }, index) => (
                <li key={index}>Row {row} ? {field} ? {message}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}

export default ImportPanel;
