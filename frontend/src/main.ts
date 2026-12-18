import { inject, isDevMode, provideAppInitializer } from "@angular/core";
import { bootstrapApplication } from "@angular/platform-browser";
import { provideHttpClient, withInterceptors } from "@angular/common/http";
import { provideStore } from "@ngrx/store";
import { provideEffects } from "@ngrx/effects";
import { provideStoreDevtools } from "@ngrx/store-devtools";
import { provideRouter } from "@angular/router";

import { AppComponent } from "./app/app.component";
import { appRoutes } from "./app/app.routes";
import { authInterceptor } from "./app/core/auth/auth.interceptor";
import { AuthService } from "./app/core/auth/auth.service";
import { authEffects } from "./app/store/auth.effects";
import { authFeatureKey, authReducer } from "./app/store/auth.reducer";
import { llmConfigEffects } from "./app/store/llm-config.effects";
import { llmConfigFeatureKey, llmConfigReducer } from "./app/store/llm-config.reducer";
import { summarizerEffects } from "./app/store/summarizer.effects";
import { summarizerFeatureKey, summarizerReducer } from "./app/store/summarizer.reducer";
import { conversationsEffects } from "./app/store/conversations/conversations.effects";
import { conversationsFeatureKey, conversationsReducer } from "./app/store/conversations/conversations.reducer";
import { uiFeatureKey, uiReducer } from "./app/store/ui/ui.reducer";
import { homeFeatureKey, homeReducer } from "./app/store/home/home.reducer";
import { homeEffects } from "./app/store/home/home.effects";
import { adminFeatureKey, adminReducer } from "./app/store/admin/admin.reducer";
import { adminEffects } from "./app/store/admin/admin.effects";
import { documentsFeatureKey, documentsReducer } from "./app/store/documents/documents.reducer";
import { documentsEffects } from "./app/store/documents/documents.effects";
import { assistantsFeatureKey, assistantsReducer } from "./app/store/assistants/assistants.reducer";
import { assistantsEffects } from "./app/store/assistants/assistants.effects";

bootstrapApplication(AppComponent, {
  providers: [
    provideHttpClient(withInterceptors([authInterceptor])),
    provideRouter(appRoutes),
    provideStore({
      [conversationsFeatureKey]: conversationsReducer,
      [uiFeatureKey]: uiReducer,
      [homeFeatureKey]: homeReducer,
      [adminFeatureKey]: adminReducer,
      [documentsFeatureKey]: documentsReducer,
      [assistantsFeatureKey]: assistantsReducer,
      [authFeatureKey]: authReducer,
      [llmConfigFeatureKey]: llmConfigReducer,
      [summarizerFeatureKey]: summarizerReducer
    }),
    provideEffects(conversationsEffects, homeEffects, adminEffects, documentsEffects, assistantsEffects, authEffects, llmConfigEffects, summarizerEffects),
    provideStoreDevtools({
      maxAge: 25,
      logOnly: !isDevMode()
    }),
    // Antes de qualquer tela: conclui o login ou leva ao Keycloak (RF-46).
    provideAppInitializer(() => inject(AuthService).initialize())
  ]
}).catch((error: unknown) => {
  console.error("Erro ao iniciar o frontend Nexus.", error);
});
