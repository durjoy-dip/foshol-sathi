// Use the existing Container Apps environment, private registry and pull identity.
param appName string = 'foshol-sathi'
param location string = resourceGroup().location
param environmentId string
param registryServer string
param pullIdentityId string
@description('Name of the writable Azure Files SMB storage registered with the environment.')
param weatherCacheStorage string
@minLength(64)
@maxLength(64)
param imageSha256 string
@description('Public IPv4 CIDR allowed to access the initial supervised release.')
param demoClientCidr string
@description('Use one warm replica for a scheduled competition demo.')
param keepWarm bool = false
@description('Enable only behind trusted Azure managed HTTP ingress with no other path to the container.')
param azureIngressClientIp bool = false
@secure()
param metContact string

resource app 'Microsoft.App/containerApps@2025-01-01' = {
  name: appName
  location: location
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${pullIdentityId}': {}
    }
  }
  properties: {
    environmentId: environmentId
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      registries: [
        {
          server: registryServer
          identity: pullIdentityId
        }
      ]
      secrets: [
        {
          name: 'met-contact'
          value: metContact
        }
      ]
      ingress: {
        external: true
        targetPort: 8080
        transport: 'http'
        allowInsecure: false
        ipSecurityRestrictions: [
          {
            name: 'supervised-release'
            ipAddressRange: demoClientCidr
            action: 'Allow'
          }
        ]
      }
    }
    template: {
      volumes: [
        {
          name: 'weather-cache'
          storageType: 'AzureFile'
          storageName: weatherCacheStorage
          mountOptions: 'uid=10001,gid=10001,dir_mode=0770,file_mode=0660'
        }
      ]
      containers: [
        {
          name: 'foshol-sathi'
          image: '${registryServer}/foshol-sathi@sha256:${imageSha256}'
          resources: {
            cpu: 2
            memory: '4Gi'
          }
          env: [
            {
              name: 'WEATHER_ENABLED'
              value: 'true'
            }
            {
              name: 'MET_TERMS_ACCEPTED'
              value: 'true'
            }
            {
              name: 'MET_CONTACT'
              secretRef: 'met-contact'
            }
            {
              name: 'TRUSTED_PROXY_IPS'
              value: ''
            }
            {
              name: 'AZURE_INGRESS_CLIENT_IP'
              value: string(azureIngressClientIp)
            }
          ]
          volumeMounts: [
            {
              volumeName: 'weather-cache'
              mountPath: '/app/data/private/met-cache'
            }
          ]
          probes: [
            {
              type: 'Startup'
              httpGet: { path: '/readyz', port: 8080 }
              periodSeconds: 5
              timeoutSeconds: 3
              failureThreshold: 24
            }
            {
              type: 'Readiness'
              httpGet: { path: '/readyz', port: 8080 }
              periodSeconds: 10
              timeoutSeconds: 3
              failureThreshold: 3
            }
            {
              type: 'Liveness'
              httpGet: { path: '/healthz', port: 8080 }
              periodSeconds: 30
              timeoutSeconds: 3
              failureThreshold: 3
            }
          ]
        }
      ]
      scale: {
        minReplicas: keepWarm ? 1 : 0
        maxReplicas: 1
        rules: [
          {
            name: 'http'
            http: { metadata: { concurrentRequests: '2' } }
          }
        ]
      }
    }
  }
}

output url string = 'https://${app.properties.configuration.ingress.fqdn}'
