export interface AssetDefinition {
    name: string;
    version: string;
    eos: string;
    eol: string;
    status: 'active' | 'expiring' | 'expired';
}

export const ASSET_DATABASE: Record<string, AssetDefinition> = {
    'win11_23h2': {
        name: 'Windows 11 Pro',
        version: '23H2',
        eos: 'Nov 11, 2025',
        eol: 'Nov 11, 2025',
        status: 'active'
    },
    'win11_22h2': {
        name: 'Windows 11 Pro',
        version: '22H2',
        eos: 'Oct 08, 2024',
        eol: 'Oct 08, 2024',
        status: 'expiring'
    },
    'win11_21h2': {
        name: 'Windows 11 Pro',
        version: '21H2',
        eos: 'Oct 10, 2023',
        eol: 'Oct 10, 2023',
        status: 'expired'
    },
    'win10_22h2': {
        name: 'Windows 10 Pro',
        version: '22H2',
        eos: 'Oct 14, 2025',
        eol: 'Oct 14, 2025',
        status: 'active'
    },
    'win10_21h2': {
        name: 'Windows 10 Pro',
        version: '21H2',
        eos: 'Jun 13, 2023',
        eol: 'Jun 13, 2023',
        status: 'expired'
    },
    'win_srv_2022': {
        name: 'Windows Server 2022',
        version: '21H2',
        eos: 'Oct 13, 2026',
        eol: 'Oct 14, 2031',
        status: 'active'
    },
    'win_srv_2019': {
        name: 'Windows Server 2019',
        version: '1809',
        eos: 'Jan 09, 2024',
        eol: 'Jan 09, 2029',
        status: 'active'
    },
    'win_srv_2016': {
        name: 'Windows Server 2016',
        version: '1607',
        eos: 'Jan 11, 2022',
        eol: 'Jan 12, 2027',
        status: 'active'
    },
    'win_srv_2012_r2': {
        name: 'Windows Server 2012 R2',
        version: '6.3',
        eos: 'Oct 10, 2023',
        eol: 'Oct 10, 2023',
        status: 'expired'
    },
    'macos_sonoma': {
        name: 'macOS Sonoma',
        version: '14.5',
        eos: 'Sep 2026',
        eol: 'Sep 2027',
        status: 'active'
    },
    'ubuntu_22_04': {
        name: 'Ubuntu Server',
        version: '22.04 LTS',
        eos: 'Apr 2027',
        eol: 'Apr 2032',
        status: 'active'
    },
    'rhel_9': {
        name: 'Red Hat Enterprise Linux',
        version: '9.3',
        eos: 'May 2032',
        eol: 'May 2032',
        status: 'active'
    },
    'centos_7': {
        name: 'CentOS',
        version: '7',
        eos: 'Jun 30, 2024',
        eol: 'Jun 30, 2024',
        status: 'expiring'
    }
};
export interface Agent {
    id: string;
    host: string;
    ip: string;
    poller: string;
    os_id: string;
    date: string;
    status: 'online' | 'warning' | 'offline';
}

export const generateAgents = (count: number): Agent[] => {
    const osIds = Object.keys(ASSET_DATABASE);
    const statuses: ('online' | 'warning' | 'offline')[] = ['online', 'warning', 'offline'];

    return Array.from({ length: count }, (_, i) => {
        const id = `AGENT-${400 - i}`;
        const os_id = osIds[i % osIds.length];
        const hostRoot = ASSET_DATABASE[os_id].name.split(' ')[0].toUpperCase();
        const host = `${hostRoot}-${Math.floor(Math.random() * 1000)}-${i}`;
        const ip = `10.20.${Math.floor(i / 254) + 40}.${i % 254}`;
        const status = statuses[i % statuses.length];

        // Random date within the last 3 months
        const date = new Date(Date.now() - Math.random() * 90 * 24 * 60 * 60 * 1000)
            .toLocaleString('en-US', { month: 'long', day: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', hour12: false })
            .replace(',', '');

        return {
            id,
            host,
            ip,
            poller: '---',
            os_id,
            date,
            status
        };
    });
};
