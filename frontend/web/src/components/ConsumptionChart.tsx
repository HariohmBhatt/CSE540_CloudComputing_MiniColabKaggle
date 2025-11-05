import React from 'react';
import { Card, CardContent, Typography, Box, Grid } from '@mui/material';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

interface Consumption {
  total_notebooks: number;
  active_notebooks: number;
  total_cpu_cores: number;
  total_memory_gb: number;
  storage_used_gb: number;
  storage_quota_gb: number;
}

interface ConsumptionChartProps {
  consumption: Consumption;
}

export const ConsumptionChart: React.FC<ConsumptionChartProps> = ({ consumption }) => {
  // Prepare data for resource usage chart
  const resourceData = [
    {
      name: 'CPU Cores',
      used: consumption.total_cpu_cores,
      available: 16 - consumption.total_cpu_cores, // Assuming 16 core system
    },
    {
      name: 'Memory (GB)',
      used: consumption.total_memory_gb,
      available: 64 - consumption.total_memory_gb, // Assuming 64GB system
    },
    {
      name: 'Storage (GB)',
      used: consumption.storage_used_gb,
      available: consumption.storage_quota_gb - consumption.storage_used_gb,
    },
  ];

  // Prepare data for notebook status pie chart
  const notebookData = [
    { name: 'Active', value: consumption.active_notebooks, color: '#4caf50' },
    { name: 'Inactive', value: consumption.total_notebooks - consumption.active_notebooks, color: '#bdbdbd' },
  ];

  return (
    <Box sx={{ mb: 4 }}>
      <Typography variant="h6" gutterBottom>
        Resource Usage Overview
      </Typography>

      <Grid container spacing={3}>
        <Grid item xs={12} md={8}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Resource Allocation
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={resourceData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" />
                  <YAxis />
                  <Tooltip />
                  <Bar dataKey="used" stackId="a" fill="#2e86ab" name="Used" />
                  <Bar dataKey="available" stackId="a" fill="#e0e0e0" name="Available" />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={4}>
          <Card>
            <CardContent>
              <Typography variant="h6" gutterBottom>
                Notebook Status
              </Typography>
              <ResponsiveContainer width="100%" height={300}>
                <PieChart>
                  <Pie
                    data={notebookData}
                    cx="50%"
                    cy="50%"
                    innerRadius={60}
                    outerRadius={100}
                    paddingAngle={5}
                    dataKey="value"
                  >
                    {notebookData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
              <Box sx={{ textAlign: 'center', mt: 2 }}>
                <Typography variant="body2">
                  {consumption.active_notebooks} of {consumption.total_notebooks} notebooks active
                </Typography>
              </Box>
            </CardContent>
          </Card>
        </Grid>
      </Grid>
    </Box>
  );
};
