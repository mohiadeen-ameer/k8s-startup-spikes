# Karpenter KWOK provider — local build

This directory contains the build recipe for running Karpenter against KWOK
(fake) nodes locally, so Karpenter can provision and consolidate simulated
cloud instances (e.g. `t2.medium` → `c5a.xlarge`) without real EC2.

## Build

```bash
# 1. Go 1.26+ and the Karpenter AWS provider source (clone with --depth 1)
# 2. Patch kwok/strategy/strategy.go to skip the live AWS pricing lookup:
#      remove the two lo.Must0(pricingProvider.UpdateOnDemandPricing / UpdateSpotPricing) calls
# 3. Cross-compile the controller for the kind node architecture:
CGO_ENABLED=0 GOOS=linux GOARCH=arm64 go build -o kwok-controller ./kwok
# 4. Build and load the image:
docker build -t kwok-karpenter:latest .
kind load docker-image kwok-karpenter:latest --name <cluster>
```

## Deploy

```bash
# install KWOK fake kubelet
UNINSTALL=false hack/install-kwok.sh
# install Karpenter with the KWOK controller image
helm upgrade --install kwok-karpenter charts/karpenter --namespace kube-system \
  --set controller.image.repository=kwok-karpenter --set controller.image.tag=latest \
  --set controller.image.digest=null --set settings.clusterName=<name> \
  --set settings.clusterEndpoint=<api-server-url> \
  --set controller.env[0].name=AWS_REGION --set controller.env[0].value=us-east-1
```

## Honest limitation

The KWOK provider is the AWS provider with the *instance launch* step replaced
by KWOK. It still initializes the AWS SDK and needs AWS credentials for:

* the EC2 **pricing** API (`Pricing:GetProducts`) — patched out above,
* the EC2 **instance-type catalog** (`DescribeInstanceTypes`) and **subnets**
  (`DescribeSubnets`) — used to build the instance-type list,
* **SSM** for AMI data.

With only dummy credentials these calls fail with `AuthFailure`, so the provider
cannot complete startup without real AWS credentials (or further patching to a
static instance-type/subnet catalog). In this project the ResoGlide controller
was therefore exercised on real kind nodes, and Karpenter's consolidation step
was demonstrated by direct node drain.
