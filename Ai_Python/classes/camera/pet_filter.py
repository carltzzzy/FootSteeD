MINIMUM_PET_SCORE = 0.6  # pets must be surer, to avoid false pets
SAME_BODY_OVERLAP = 0.7  # a pet box this much inside a person box is that person

class PetFilter:
    """Removes "pets" that are really a part of a person."""

    def remove_false_pets(self, detections):
        """Return the people first, then only the pets that are real."""
        people = []
        pets = []
        for detection in detections:
            if detection.categories[0].category_name == "person":
                people.append(detection)
            elif detection.categories[0].score >= MINIMUM_PET_SCORE:
                pets.append(detection)
        real_pets = []
        for pet in pets:
            if not self.is_on_a_person(pet.bounding_box, people):
                real_pets.append(pet)
        return people + real_pets

    def is_on_a_person(self, pet_box, people):
        for person in people:
            box = person.bounding_box
            right = min(pet_box.origin_x + pet_box.width, box.origin_x + box.width)
            bottom = min(pet_box.origin_y + pet_box.height, box.origin_y + box.height)
            left = max(pet_box.origin_x, box.origin_x)
            top = max(pet_box.origin_y, box.origin_y)
            shared_width = max(0, right - left)
            shared_height = max(0, bottom - top)
            shared_area = shared_width * shared_height
            pet_area = pet_box.width * pet_box.height
            if shared_area > SAME_BODY_OVERLAP * pet_area:
                return True
        return False