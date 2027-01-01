# Operating

## Set up a real cluster

1. Install [Argo CD](https://argo-cd.readthedocs.io/en/stable/getting_started/), the [External Secrets Operator](https://external-secrets.io/latest/introduction/getting-started/), and an ingress controller.
2. Fork this repository. In `argocd/`, replace its address with the address of your fork. In `argocd/environments.yaml`, keep only the environments that this cluster should run.
3. In `environments/`, set `url` and the other values of each environment. Put the TLS certificate for the address in a secret named `risk-tls`, in the namespace `risk-<environment>`.
4. Create a `ClusterSecretStore` named `risk-<environment>` that reads your vault. It needs these entries:

   | Vault entry | Holds |
   |---|---|
   | `ADMIN-DATABASE-URL` | The PostgreSQL connection string. The infrastructure repository writes this one |
   | `REDIS-URL` | The Redis connection string |
   | `BETTER-AUTH-SECRET` | A long random value that signs the sessions |
   | `OPENAI-API-KEY` | The key of the model service |

5. Create the tables with the application's SQL files.
6. Apply the Argo CD settings:

   ```bash
   kubectl apply -f argocd/
   ```

Argo CD does everything after that.

## Deploy, promote, and roll back

- **Deploy:** change `version` in `environments/dev.yaml` and merge.
- **Promote:** make the same change in the next environment's file.
- **Roll back:** revert the commit and merge. Do not roll back in Argo CD, because it would return to what Git says.

## Change a secret

Change it in the vault. The operator copies it within an hour. Then restart the services that use it:

```bash
kubectl rollout restart deployment/backend deployment/auth-service -n risk-<environment>
```

## When something is wrong

```bash
kubectl get applications -n argocd
kubectl describe application risk-<environment> -n argocd
kubectl get pods -n risk-<environment>
kubectl logs deployment/backend -n risk-<environment>
```

For the demo, put `docker exec risk-gitops-demo` before each command.
