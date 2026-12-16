package com.covoit.controller;

import com.covoit.dao.UtilisateurDao;
import com.covoit.model.Utilisateur;
import jakarta.servlet.RequestDispatcher;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.junit.jupiter.MockitoSettings;
import org.mockito.quality.Strictness;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT)
class InscriptionServletTest {

    @Mock UtilisateurDao utilisateurDao;
    @Mock HttpServletRequest request;
    @Mock HttpServletResponse response;
    @Mock RequestDispatcher dispatcher;
    @InjectMocks InscriptionServlet servlet;

    @BeforeEach
    void setUp() {
        when(request.getContextPath()).thenReturn("/covoiturage");
        when(request.getRequestDispatcher(anyString())).thenReturn(dispatcher);
        when(request.getParameter("nom")).thenReturn("Dupont");
        when(request.getParameter("prenom")).thenReturn("Jean");
        when(request.getParameter("email")).thenReturn("jean@test.fr");
        when(request.getParameter("motDePasse")).thenReturn("secret");
    }

    private Utilisateur utilisateurCree() {
        ArgumentCaptor<Utilisateur> captor = ArgumentCaptor.forClass(Utilisateur.class);
        verify(utilisateurDao).creer(captor.capture());
        return captor.getValue();
    }

    @Test
    void conducteurAvecPlacesEtZone() throws Exception {
        when(request.getParameter("role")).thenReturn("conducteur");
        when(request.getParameter("placesDisponibles")).thenReturn("3");
        when(request.getParameter("zone")).thenReturn("Nord");

        servlet.doPost(request, response);

        Utilisateur u = utilisateurCree();
        assertEquals("jean@test.fr", u.getEmail());
        assertEquals(3, u.getPlacesDisponibles());
        assertEquals("Nord", u.getZone());
        assertFalse(u.getDisponible());
        verify(response).sendRedirect("/covoiturage/connexion?succes=1");
    }

    @Test
    void conducteurSansPlacesRenseigneesADesPlacesAZero() throws Exception {
        when(request.getParameter("role")).thenReturn("les_deux");
        when(request.getParameter("placesDisponibles")).thenReturn("");

        servlet.doPost(request, response);

        assertEquals(0, utilisateurCree().getPlacesDisponibles());
    }

    @Test
    void passagerSansInfosConducteur() throws Exception {
        when(request.getParameter("role")).thenReturn("passager");

        servlet.doPost(request, response);

        Utilisateur u = utilisateurCree();
        assertEquals("passager", u.getRole());
        assertNull(u.getPlacesDisponibles());
        assertNull(u.getZone());
    }

    @Test
    void erreurDeCreationRenvoieSurLeFormulaire() throws Exception {
        when(request.getParameter("role")).thenReturn("passager");
        doThrow(new RuntimeException("email deja utilise")).when(utilisateurDao).creer(any());

        servlet.doPost(request, response);

        verify(request).setAttribute(eq("erreur"), any());
        verify(request).getRequestDispatcher("/WEB-INF/views/inscription.jsp");
        verify(dispatcher).forward(request, response);
        verify(response, never()).sendRedirect(any());
    }
}
