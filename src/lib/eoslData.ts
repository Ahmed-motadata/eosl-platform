export type EOSLStatus = 'active' | 'expiring' | 'expired';

export interface EOSLDefinition {
    id: string | number;
    product_id?: string;
    assetType: string;
    osName: string;
    vendor: string;
    version: string;
    eos: string;
    eol: string;
    status: EOSLStatus;
    agentsAffected: number;
    notes?: string;
    source?: string;
    sourceType?: string;
    is_manual_override?: boolean | number;
}

export const EOSL_DEFINITIONS: EOSLDefinition[] = [];


export const ASSET_TYPES = ['All', 'Software', 'Hardware', 'Driver', 'OS', 'Network Device', 'Server'];
export const STATUSES = ['All', 'active', 'expiring', 'expired'];
