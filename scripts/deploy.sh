#!/bin/bash
set -e

NAMESPACE="cadaster"
APISIX_NAMESPACE="apisix"

echo "🚀 Deploying Cadaster Services..."

# 1️⃣ Create namespace if not exists
kubectl apply -f ../k8s/namespaces.yaml

# 2️⃣ Deploy database secret
kubectl apply -f ../k8s/cadaster-db-secret.yaml -n $NAMESPACE

# 3️⃣ Deploy services
kubectl apply -f ../k8s/registry-deployment.yaml -n $NAMESPACE
kubectl apply -f ../k8s/validation-deployment.yaml -n $NAMESPACE
kubectl apply -f ../k8s/search-deployment.yaml -n $NAMESPACE

echo "⏳ Waiting for services to be ready..."
kubectl wait --for=condition=available deployment/registry-service -n $NAMESPACE --timeout=120s
kubectl wait --for=condition=available deployment/validation-service -n $NAMESPACE --timeout=120s
kubectl wait --for=condition=available deployment/search-service -n $NAMESPACE --timeout=120s

echo "✅ Services are ready!"

# 4️⃣ Wait for APISIX to be ready
echo "⏳ Waiting for APISIX pods..."
APISIX_READY=0
for i in {1..20}; do
  READY=$(kubectl get pods -n $APISIX_NAMESPACE -l app=apisix -o jsonpath='{.items[*].status.containerStatuses[*].ready}' | grep false || true)
  if [ -z "$READY" ]; then
    APISIX_READY=1
    break
  else
    echo "⚠️ APISIX not ready yet, retrying in 5s..."
    sleep 5
  fi
done

if [ "$APISIX_READY" -ne 1 ]; then
  echo "❌ APISIX not ready after 20 retries. Exiting..."
  exit 1
fi

echo "✅ APISIX is ready! Applying routes and plugins..."

# 5️⃣ Apply APISIX routes and plugins
kubectl apply -f ../apisix/plugins.yaml -n $APISIX_NAMESPACE
kubectl apply -f ../apisix/routes.yaml -n $APISIX_NAMESPACE

echo "🎉 Deployment complete!"
