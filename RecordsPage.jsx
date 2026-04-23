import React, { useState, useEffect } from 'react';
import { Container, Form, Button, Card, Table, Badge } from 'react-bootstrap';
import toast from 'react-hot-toast';
import { attendanceService, studentService } from '../services/api';
import './RecordsPage.css';

const RecordsPage = () => {
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(false);
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    loadRecords();
  }, [selectedDate]);

  const loadRecords = async () => {
    setLoading(true);
    try {
      const [recordsRes, summaryRes] = await Promise.all([
        attendanceService.getByDate(selectedDate),
        attendanceService.getSummary(selectedDate),
      ]);

      console.log('Records Response:', recordsRes.data);
      console.log('Summary Response:', summaryRes.data);
      
      setRecords(recordsRes.data.records || []);
      setSummary(summaryRes.data.summary || null);
      
      if (!recordsRes.data.records || recordsRes.data.records.length === 0) {
        console.warn('No records found for date:', selectedDate);
      }
    } catch (error) {
      console.error('Error loading records:', error.response?.data || error.message);
      toast.error('Failed to load records: ' + (error.response?.data?.error || error.message));
    } finally {
      setLoading(false);
    }
  };

  const exportToCSV = () => {
    if (records.length === 0) {
      toast.error('No records to export');
      return;
    }

    let csv = 'Student ID,Name,Status,Timestamp,Date\n';
    records.forEach((record) => {
      csv += `${record.student_id},"${record.name}",${record.status},${record.timestamp},${record.date}\n`;
    });

    const element = document.createElement('a');
    element.setAttribute('href', 'data:text/plain;charset=utf-8,' + encodeURIComponent(csv));
    element.setAttribute('download', `attendance_${selectedDate}.csv`);
    element.style.display = 'none';
    document.body.appendChild(element);
    element.click();
    document.body.removeChild(element);

    toast.success('Records exported to CSV');
  };

  return (
    <Container fluid className="records-page p-4">
      <h1 className="mb-4">📋 Attendance Records</h1>

      <Card className="mb-4 filter-card">
        <Card.Body>
          <div className="d-flex gap-3 align-items-end flex-wrap">
            <div>
              <Form.Label>Select Date</Form.Label>
              <Form.Control
                type="date"
                value={selectedDate}
                onChange={(e) => setSelectedDate(e.target.value)}
              />
            </div>
            <Button variant="primary" onClick={loadRecords} disabled={loading}>
              🔄 Load Records
            </Button>
            <Button variant="success" onClick={exportToCSV}>
              📥 Export CSV
            </Button>
          </div>
        </Card.Body>
      </Card>

      {summary && (
        <div className="row mb-4 g-3">
          <div className="col-md-3">
            <Card className="stat-card">
              <Card.Body className="text-center">
                <h5 className="text-muted">Total Students</h5>
                <h2 className="text-primary">{summary.total_students}</h2>
              </Card.Body>
            </Card>
          </div>
          <div className="col-md-3">
            <Card className="stat-card">
              <Card.Body className="text-center">
                <h5 className="text-muted">Present</h5>
                <h2 className="text-success">{summary.present}</h2>
              </Card.Body>
            </Card>
          </div>
          <div className="col-md-3">
            <Card className="stat-card">
              <Card.Body className="text-center">
                <h5 className="text-muted">Absent</h5>
                <h2 className="text-danger">{summary.absent}</h2>
              </Card.Body>
            </Card>
          </div>
          <div className="col-md-3">
            <Card className="stat-card">
              <Card.Body className="text-center">
                <h5 className="text-muted">Attendance %</h5>
                <h2 className="text-info">{summary.percentage.toFixed(1)}%</h2>
              </Card.Body>
            </Card>
          </div>
        </div>
      )}

      <Card className="records-card">
        <Card.Header className="bg-info text-white">
          Attendance for {selectedDate}
        </Card.Header>
        <Card.Body className="p-0">
          {loading ? (
            <div className="text-center p-4">
              <div className="spinner-border" role="status">
                <span className="visually-hidden">Loading...</span>
              </div>
            </div>
          ) : records.length === 0 ? (
            <p className="p-4 text-muted mb-0">No records found for this date</p>
          ) : (
            <div className="table-responsive">
              <Table hover className="mb-0">
                <thead className="table-light">
                  <tr>
                    <th>Student ID</th>
                    <th>Name</th>
                    <th>Status</th>
                    <th>Timestamp</th>
                  </tr>
                </thead>
                <tbody>
                  {records.map((record, index) => (
                    <tr key={index}>
                      <td>{record.student_id}</td>
                      <td>{record.name}</td>
                      <td>
                        {record.status === 'Present' ? (
                          <Badge bg="success">✅ Present</Badge>
                        ) : (
                          <Badge bg="danger">❌ Absent</Badge>
                        )}
                      </td>
                      <td>{record.timestamp || '-'}</td>
                    </tr>
                  ))}
                </tbody>
              </Table>
            </div>
          )}
        </Card.Body>
      </Card>
    </Container>
  );
};

export default RecordsPage;
