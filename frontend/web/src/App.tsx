import React, { useState, useEffect } from 'react';
import { ThemeProvider, createTheme } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import {
  Container,
  Box,
  Typography,
  Card,
  CardContent,
  Button,
  Grid,
  Chip,
  LinearProgress,
  Alert,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Fab
} from '@mui/material';
import {
  PlayArrow,
  Stop,
  Launch,
  AccountCircle,
  Memory,
  Storage,
  DeveloperBoard,
  Refresh,
  Add
} from '@mui/icons-material';
import axios from 'axios';
import { ConsumptionChart } from './components/ConsumptionChart.tsx';

const theme = createTheme({
  palette: {
    primary: {
      main: '#2e86ab',
    },
    secondary: {
      main: '#a23b72',
    },
  },
});

interface User {
  name: string;
  admin: boolean;
  created?: string;
  last_activity?: string;
}

interface Notebook {
  name: string;
  ready: boolean;
  pending?: string;
  url?: string;
  progress_url?: string;
  started?: string;
  user_options?: any;
  container_id?: string;
  cpu_usage?: number;
  memory_usage?: number;
  memory_limit?: number;
}

interface Consumption {
  total_notebooks: number;
  active_notebooks: number;
  total_cpu_cores: number;
  total_memory_gb: number;
  storage_used_gb: number;
  storage_quota_gb: number;
}

function App() {
  const [user, setUser] = useState<User | null>(null);
  const [notebooks, setNotebooks] = useState<Notebook[]>([]);
  const [consumption, setConsumption] = useState<Consumption | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isPageVisible, setIsPageVisible] = useState(true);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  // Check JupyterHub authentication on app startup
  useEffect(() => {
    checkJupyterHubAuth();
  }, []);

  const checkJupyterHubAuth = async () => {
    try {
      // Try to get current user info from our API
      // This will work if the user is authenticated through JupyterHub
      const userResponse = await axios.get('/api/auth/current-user');
      setUser(userResponse.data);
      setIsAuthenticated(true);
      sessionStorage.setItem('jupyterhub-user', userResponse.data.name);
      setLoading(false);
    } catch (err: any) {
      // Not authenticated or API error, redirect to JupyterHub login
      setLoading(false);
      window.location.href = `https://localhost/hub/login?next=${encodeURIComponent(window.location.href)}`;
    }
  };

  // Handle page visibility changes to reduce API calls when user is not viewing
  useEffect(() => {
    const handleVisibilityChange = () => {
      setIsPageVisible(!document.hidden);
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);
    return () => document.removeEventListener('visibilitychange', handleVisibilityChange);
  }, []);

  useEffect(() => {
    // Only load data if we are authenticated
    if (isAuthenticated) {
      loadData();
    }
  }, [isAuthenticated]);

  useEffect(() => {
    // Set up periodic refresh every 60 seconds
    if (isAuthenticated && user) {
      const interval = setInterval(() => {
        if (isPageVisible) {
          loadData(false);
        }
      }, 60000);

      return () => clearInterval(interval);
    }
  }, [isAuthenticated, user, isPageVisible]);

  const loadData = async (showLoading = true) => {
    try {
      if (showLoading) setLoading(true);
      setError(null);

      const username = sessionStorage.getItem('jupyterhub-user');
      if (!username) {
        throw new Error('No user session found');
      }

      // Load notebooks and consumption data
      const [notebooksRes, consumptionRes] = await Promise.all([
        axios.get(`/api/user/${username}/notebooks`),
        axios.get(`/api/user/${username}/consumption`)
      ]);

      setNotebooks(notebooksRes.data);
      setConsumption(consumptionRes.data);
      setLastUpdated(new Date());
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load data');
      // If auth fails, redirect to login
      if (err.response?.status === 401 || err.response?.status === 403) {
        setIsAuthenticated(false);
        setUser(null);
        sessionStorage.removeItem('jupyterhub-user');
        window.location.href = `https://localhost/hub/login?next=${encodeURIComponent(window.location.href)}`;
      }
    } finally {
      if (showLoading) setLoading(false);
    }
  };

  const refreshData = () => {
    loadData(true);
  };

  const handleLogout = () => {
    // Redirect to JupyterHub logout
    window.location.href = 'https://localhost/hub/logout';
  };

  const startNotebook = async (serverName: string = '') => {
    try {
      setLoading(true);
      const username = sessionStorage.getItem('jupyterhub-user');
      if (!username) {
        throw new Error('No user session found');
      }

      const endpoint = serverName
        ? `/api/user/${username}/spawn-server/${serverName}`
        : `/api/user/${username}/spawn-redirect`;
      const response = await axios.post(endpoint);
      if (response.data.action === 'redirect') {
        // Redirect to JupyterHub spawn page
        window.location.href = response.data.url;
      }
    } catch (err: any) {
      setError(`Failed to start notebook: ${err.response?.data?.detail || 'Unknown error'}`);
      setLoading(false);
    }
  };

  const [newNotebookName, setNewNotebookName] = useState('');
  const [showCreateDialog, setShowCreateDialog] = useState(false);

  const createNewNotebook = async () => {
    if (!newNotebookName.trim()) return;
    await startNotebook(newNotebookName);
    setNewNotebookName('');
    setShowCreateDialog(false);
  };

  const stopNotebook = async (serverName: string) => {
    try {
      const username = sessionStorage.getItem('jupyterhub-user');
      if (!username) {
        throw new Error('No user session found');
      }
      await axios.delete(`/api/user/${username}/notebooks/${serverName}`);
      await loadData(); // Refresh data
    } catch (err: any) {
      setError(`Failed to stop notebook: ${err.response?.data?.detail || 'Unknown error'}`);
    }
  };

  const openNotebook = async () => {
    try {
      const username = sessionStorage.getItem('jupyterhub-user');
      if (!username) {
        throw new Error('No user session found');
      }
      const response = await axios.get(`/api/user/${username}/redirect`);
      window.open(response.data.redirect_url, '_blank');
    } catch (err: any) {
      setError('No active notebook to open');
    }
  };

  if (loading && !user) {
    return (
      <Container maxWidth="lg">
        <Box sx={{ display: 'flex', justifyContent: 'center', mt: 4 }}>
          <LinearProgress sx={{ width: '100%', maxWidth: 400 }} />
        </Box>
      </Container>
    );
  }

  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <Container maxWidth="lg" sx={{ py: 4 }}>
        {/* Header */}
        <Box sx={{ mb: 4 }}>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Typography variant="h3" component="h1">
              🖥️ Mini-Colab Dashboard
            </Typography>
            {user && (
              <>
                <Button
                  variant="outlined"
                  startIcon={<Refresh />}
                  onClick={refreshData}
                  disabled={loading}
                  size="small"
                  sx={{ mr: 1 }}
                >
                  Refresh
                </Button>
                <Button
                  variant="outlined"
                  color="secondary"
                  onClick={handleLogout}
                  size="small"
                >
                  Logout
                </Button>
              </>
            )}
          </Box>
          {user && (
            <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <AccountCircle />
                <Typography variant="h6">
                  Welcome, {user.name}
                  {user.admin && <Chip label="Admin" color="primary" size="small" sx={{ ml: 1 }} />}
                </Typography>
              </Box>
              {lastUpdated && (
                <Typography variant="body2" color="text.secondary">
                  Last updated: {lastUpdated.toLocaleTimeString()}
                </Typography>
              )}
            </Box>
          )}
        </Box>

        {/* Error Alert */}
        {error && (
          <Alert severity="error" sx={{ mb: 3 }} onClose={() => setError(null)}>
            {error}
          </Alert>
        )}

        {/* Consumption Overview */}
        {consumption && (
          <Grid container spacing={3} sx={{ mb: 4 }}>
            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    <DeveloperBoard sx={{ mr: 1, verticalAlign: 'middle' }} />
                    Notebooks
                  </Typography>
                  <Typography variant="h4" color="primary">
                    {consumption.active_notebooks} / {consumption.total_notebooks}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Active / Total notebooks
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12} md={6}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    <Memory sx={{ mr: 1, verticalAlign: 'middle' }} />
                    Resources
                  </Typography>
                  <Typography variant="h4" color="primary">
                    {consumption.total_cpu_cores} CPU, {consumption.total_memory_gb} GB RAM
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    Currently allocated
                  </Typography>
                </CardContent>
              </Card>
            </Grid>

            <Grid item xs={12}>
              <Card>
                <CardContent>
                  <Typography variant="h6" gutterBottom>
                    <Storage sx={{ mr: 1, verticalAlign: 'middle' }} />
                    Storage Usage
                  </Typography>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                    <Box sx={{ flexGrow: 1 }}>
                      <LinearProgress
                        variant="determinate"
                        value={(consumption.storage_used_gb / consumption.storage_quota_gb) * 100}
                        sx={{ height: 10, borderRadius: 5 }}
                      />
                    </Box>
                    <Typography variant="body2">
                      {consumption.storage_used_gb} / {consumption.storage_quota_gb} GB
                    </Typography>
                  </Box>
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        )}

        {/* Notebooks Management */}
        <Card sx={{ mb: 4 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              My Notebooks
            </Typography>

            {notebooks.length === 0 ? (
              <Box sx={{ textAlign: 'center', py: 4 }}>
                <Typography variant="body1" color="text.secondary" gutterBottom>
                  No notebooks found. Start your first notebook to get coding!
                </Typography>
                <Button
                  variant="contained"
                  startIcon={<PlayArrow />}
                  onClick={() => startNotebook()}
                  disabled={loading}
                  sx={{ mt: 2 }}
                >
                  Start Primary Notebook
                </Button>
              </Box>
            ) : (
              <Box sx={{ mb: 3 }}>
                <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                  <Typography variant="h6">Your Notebooks</Typography>
                  <Button
                    variant="outlined"
                    startIcon={<PlayArrow />}
                    onClick={() => startNotebook()}
                    disabled={loading}
                    size="small"
                  >
                    Start Primary
                  </Button>
                </Box>
              </Box>
            )}

            {notebooks.length > 0 && (
              <Grid container spacing={2}>
                {notebooks.map((notebook) => (
                  <Grid item xs={12} md={6} key={notebook.name}>
                    <Card variant="outlined">
                      <CardContent>
                        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
                          <Typography variant="h6">
                            {notebook.name ? `${notebook.name} Notebook` : 'Primary Notebook'}
                          </Typography>
                          <Chip
                            label={notebook.ready ? 'Running' : notebook.pending || 'Stopped'}
                            color={notebook.ready ? 'success' : notebook.pending ? 'warning' : 'default'}
                            size="small"
                          />
                        </Box>

                        {notebook.user_options && (
                          <Box sx={{ mb: 2 }}>
                            <Typography variant="body2" color="text.secondary">
                              CPU: {notebook.user_options.cpu} cores | RAM: {notebook.user_options.mem} GB | Storage: {notebook.user_options.home_quota} GB
                            </Typography>
                          </Box>
                        )}

                        {notebook.ready && notebook.cpu_usage !== undefined && (
                          <Box sx={{ mb: 2 }}>
                            <Typography variant="body2">
                              CPU: {notebook.cpu_usage}% | Memory: {notebook.memory_usage?.toFixed(1)} GB
                              {notebook.memory_limit && ` / ${notebook.memory_limit.toFixed(1)} GB`}
                            </Typography>
                          </Box>
                        )}

                        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
                          {!notebook.ready && !notebook.pending && (
                            <Button
                              size="small"
                              variant="contained"
                              startIcon={<PlayArrow />}
                              onClick={startNotebook}
                              disabled={loading}
                            >
                              Start
                            </Button>
                          )}

                          {notebook.ready && (
                            <>
                              <Button
                                size="small"
                                variant="outlined"
                                startIcon={<Launch />}
                                onClick={openNotebook}
                              >
                                Open Notebook
                              </Button>
                              <Button
                                size="small"
                                variant="outlined"
                                color="error"
                                startIcon={<Stop />}
                                onClick={() => stopNotebook(notebook.name)}
                              >
                                Stop
                              </Button>
                            </>
                          )}

                          {notebook.pending && (
                            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                              <LinearProgress size={20} />
                              <Typography variant="body2">{notebook.pending}...</Typography>
                            </Box>
                          )}
                        </Box>
                      </CardContent>
                    </Card>
                  </Grid>
                ))}

                {/* Add button to go to JupyterHub if no primary notebook */}
                {notebooks.length > 0 && !notebooks.some(nb => nb.name === "" && nb.ready) && (
                  <Grid item xs={12}>
                    <Box sx={{ textAlign: 'center', mt: 2 }}>
                      <Typography variant="body2" color="text.secondary" gutterBottom>
                        Need to configure your notebook? Go to JupyterHub for advanced options.
                      </Typography>
                      <Button
                        variant="outlined"
                        onClick={() => window.location.href = 'https://localhost/hub'}
                        sx={{ mt: 1 }}
                      >
                        Open JupyterHub
                      </Button>
                    </Box>
                  </Grid>
                )}
              </Grid>
            )}
          </CardContent>
        </Card>

        {/* Consumption Chart */}
        {consumption && <ConsumptionChart consumption={consumption} />}

        {/* Floating Action Button for creating new notebooks */}
        <Fab
          color="primary"
          aria-label="create notebook"
          sx={{ position: 'fixed', bottom: 16, right: 16 }}
          onClick={() => setShowCreateDialog(true)}
        >
          <Add />
        </Fab>

        {/* Create New Notebook Dialog */}
        <Dialog open={showCreateDialog} onClose={() => setShowCreateDialog(false)}>
          <DialogTitle>Create New Notebook</DialogTitle>
          <DialogContent>
            <TextField
              autoFocus
              margin="dense"
              label="Notebook Name"
              fullWidth
              variant="outlined"
              value={newNotebookName}
              onChange={(e) => setNewNotebookName(e.target.value)}
              placeholder="e.g., gpu-notebook, analysis-workspace"
              helperText="Leave empty for default notebook"
            />
          </DialogContent>
          <DialogActions>
            <Button onClick={() => setShowCreateDialog(false)}>Cancel</Button>
            <Button onClick={createNewNotebook} variant="contained">
              Create Notebook
            </Button>
          </DialogActions>
        </Dialog>
      </Container>

    </ThemeProvider>
  );
}

export default App;
