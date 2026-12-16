package com.covoit.dao;

import com.covoit.model.Utilisateur;
import jakarta.persistence.EntityManager;
import jakarta.persistence.NoResultException;
import jakarta.persistence.TypedQuery;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class UtilisateurDaoTest {

    @Mock EntityManager em;
    @Mock TypedQuery<Utilisateur> query;
    @InjectMocks UtilisateurDao dao;

    @BeforeEach
    void setUp() {
        when(em.createQuery(anyString(), eq(Utilisateur.class))).thenReturn(query);
    }

    @Test
    void trouveUnUtilisateurParEmail() {
        Utilisateur u = new Utilisateur();
        u.setEmail("jean@test.fr");
        when(query.getSingleResult()).thenReturn(u);

        assertSame(u, dao.trouverParEmail("jean@test.fr"));
        verify(query).setParameter("email", "jean@test.fr");
    }

    @Test
    void emailInconnuRetourneNull() {
        when(query.getSingleResult()).thenThrow(new NoResultException());

        assertNull(dao.trouverParEmail("inconnu@test.fr"));
    }
}
