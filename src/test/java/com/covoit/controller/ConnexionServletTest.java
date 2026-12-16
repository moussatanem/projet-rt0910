package com.covoit.controller;

import com.covoit.dao.UtilisateurDao;
import com.covoit.model.Utilisateur;
import jakarta.servlet.RequestDispatcher;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import jakarta.servlet.http.HttpSession;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.junit.jupiter.MockitoSettings;
import org.mockito.quality.Strictness;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT)
class ConnexionServletTest {

    @Mock UtilisateurDao utilisateurDao;
    @Mock HttpServletRequest request;
    @Mock HttpServletResponse response;
    @Mock HttpSession session;
    @Mock RequestDispatcher dispatcher;
    @InjectMocks ConnexionServlet servlet;

    private Utilisateur jean;

    @BeforeEach
    void setUp() {
        jean = new Utilisateur();
        jean.setEmail("jean@test.fr");
        jean.setMotDePasse("secret");

        when(request.getContextPath()).thenReturn("/covoiturage");
        when(request.getSession()).thenReturn(session);
        when(request.getRequestDispatcher(anyString())).thenReturn(dispatcher);
        when(request.getParameter("email")).thenReturn("jean@test.fr");
    }

    @Test
    void identifiantsCorrectsOuvrentLaSession() throws Exception {
        when(request.getParameter("motDePasse")).thenReturn("secret");
        when(utilisateurDao.trouverParEmail("jean@test.fr")).thenReturn(jean);

        servlet.doPost(request, response);

        verify(session).setAttribute("utilisateur", jean);
        verify(response).sendRedirect("/covoiturage/dashboard");
    }

    @Test
    void mauvaisMotDePasseEstRefuse() throws Exception {
        when(request.getParameter("motDePasse")).thenReturn("faux");
        when(utilisateurDao.trouverParEmail("jean@test.fr")).thenReturn(jean);

        servlet.doPost(request, response);

        verify(session, never()).setAttribute(anyString(), any());
        verify(request).setAttribute("erreur", "Identifiants invalides");
        verify(dispatcher).forward(request, response);
    }

    @Test
    void emailInconnuEstRefuse() throws Exception {
        when(request.getParameter("motDePasse")).thenReturn("secret");
        when(utilisateurDao.trouverParEmail("jean@test.fr")).thenReturn(null);

        servlet.doPost(request, response);

        verify(session, never()).setAttribute(anyString(), any());
        verify(request).setAttribute("erreur", "Identifiants invalides");
        verify(response, never()).sendRedirect(anyString());
    }
}
