import { useState } from 'react';
import {
    Box,
    TextField,
    Button,
    Table,
    TableHead,
    TableRow,
    TableCell,
    TableBody,
    Link,
    Typography,
} from '@mui/material';
import axios from 'axios';

const endpointMapping = {
    'Notion': 'notion',
    'Airtable': 'airtable',
    'HubSpot': 'hubspot',
};

export const DataForm = ({ integrationType, credentials }) => {
    const [loadedData, setLoadedData] = useState(null);
    const endpoint = endpointMapping[integrationType];
    const isArray = Array.isArray(loadedData);
    const displayValue = !isArray && loadedData ? JSON.stringify(loadedData, null, 2) : '';

    const handleLoad = async () => {
        try {
            const formData = new FormData();
            formData.append('credentials', JSON.stringify(credentials));
            // HubSpot route name differs slightly in backend (get_hubspot_items)
            const path = endpoint === 'hubspot' ? 'get_hubspot_items' : 'load';
            const response = await axios.post(`http://localhost:8000/integrations/${endpoint}/${path}`, formData);
            const data = response.data;
            console.log('Loaded Integration Items:', data);
            setLoadedData(data);
        } catch (e) {
            alert(e?.response?.data?.detail);
        }
    }

    return (
        <Box display='flex' justifyContent='center' alignItems='center' flexDirection='column' width='100%'>
            <Box display='flex' flexDirection='column' width='100%'>
                {isArray && loadedData?.length > 0 ? (
                    <>
                        <Typography variant="subtitle1" sx={{ mt: 2 }}>Loaded Data</Typography>
                        <Table size="small" sx={{ mt: 1 }}>
                            <TableHead>
                                <TableRow>
                                    <TableCell>Name</TableCell>
                                    <TableCell>Type</TableCell>
                                    <TableCell>Created</TableCell>
                                    <TableCell>Last Modified</TableCell>
                                    <TableCell>ID</TableCell>
                                </TableRow>
                            </TableHead>
                            <TableBody>
                                {loadedData.map((item, idx) => (
                                    <TableRow key={item.id || idx}>
                                        <TableCell>
                                            {item?.url ? (
                                                <Link href={item.url} target="_blank" rel="noreferrer">
                                                    {item?.name || '(no name)'}
                                                </Link>
                                            ) : (
                                                item?.name || '(no name)'
                                            )}
                                        </TableCell>
                                        <TableCell>{item?.type || ''}</TableCell>
                                        <TableCell>{item?.creation_time || ''}</TableCell>
                                        <TableCell>{item?.last_modified_time || ''}</TableCell>
                                        <TableCell>{item?.id || ''}</TableCell>
                                    </TableRow>
                                ))}
                            </TableBody>
                        </Table>
                    </>
                ) : (
                    <TextField
                        label="Loaded Data"
                        value={displayValue}
                        sx={{ mt: 2 }}
                        InputLabelProps={{ shrink: true }}
                        multiline
                        minRows={6}
                        disabled
                    />
                )}
                <Button
                    onClick={handleLoad}
                    sx={{mt: 2}}
                    variant='contained'
                >
                    Load Data
                </Button>
                <Button
                    onClick={() => setLoadedData(null)}
                    sx={{mt: 1}}
                    variant='contained'
                >
                    Clear Data
                </Button>
            </Box>
        </Box>
    );
}
