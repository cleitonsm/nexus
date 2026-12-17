import { Injectable } from "@angular/core";
import { HttpClient } from "@angular/common/http";
import { Observable } from "rxjs";

import { HomeAssistants } from "../../shared/models/nexus.models";

/** SPEC-016: acesso rapido da tela inicial do usuario do token (SPEC-022, D2). */
@Injectable({ providedIn: "root" })
export class HomeApiService {
  private readonly baseUrl = "/api";

  constructor(private readonly http: HttpClient) {}

  getHomeAssistants(): Observable<HomeAssistants> {
    return this.http.get<HomeAssistants>(`${this.baseUrl}/me/home-assistants`);
  }

  saveHomeAssistants(body: {
    assistant_ids: string[];
    default_assistant_id: string;
  }): Observable<HomeAssistants> {
    return this.http.put<HomeAssistants>(`${this.baseUrl}/me/home-assistants`, body);
  }
}
